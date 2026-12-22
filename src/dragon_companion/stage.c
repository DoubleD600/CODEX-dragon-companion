/* Longlong's CPU Live2D stage. Interpolation and draw order are evaluated by
   Purism Core. Only the normal, premultiplied, two-sided mesh subset used by
   our own model is rendered here. All textures are owned by the Qt bridge. */
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include "PurismCore.h"

#ifdef _WIN32
#define LLAPI __declspec(dllexport)
#else
#define LLAPI __attribute__((visibility("default")))
#endif
typedef uint32_t Pixel;
typedef struct { float x,y,u,v; } Vertex;
typedef struct {
    void *raw_moc, *raw_instance;
    csmModel *m;
    int count, parameters, *index;
    csmVector2 size, center;
    float scale;
    Vertex *scratch;
    unsigned short *visible;
    int *offsets, atlas_dim;
} Stage;

static void *reserve_aligned(void **keep,size_t size) {
    *keep = calloc(1,size+63);
    return *keep ? (void*)(((uintptr_t)*keep+63u)&~(uintptr_t)63u):NULL;
}
LLAPI void ll_close(Stage *s) {
    if(!s)return;
    free(s->raw_moc); free(s->raw_instance); free(s->index);
    free(s->scratch); free(s->visible); free(s->offsets); free(s);
}
LLAPI Stage *ll_open(const unsigned char *bytes, unsigned length) {
    if(!bytes || length < 1984 || length > 128u*1024*1024 || memcmp(bytes,"MOC3",4))return NULL;
    Stage *s=(Stage*)calloc(1,sizeof(Stage));
    if(!s)return NULL;
    void *mem=reserve_aligned(&s->raw_moc,length);
    if(!mem)goto fail;
    memcpy(mem,bytes,length);
    if(!csmHasMocConsistency(mem,length))goto fail;
    csmMoc *moc=csmReviveMocInPlace(mem,length);
    if(!moc)goto fail;
    unsigned n=csmGetSizeofModel(moc);
    if(!n||n>128u*1024*1024)goto fail;
    mem=reserve_aligned(&s->raw_instance,n);
    if(!mem)goto fail;
    s->m=csmInitializeModelInPlace(moc,mem,n);
    if(!s->m)goto fail;
    s->count=csmGetDrawableCount(s->m);
    s->parameters=csmGetParameterCount(s->m);
    if(s->count<1 || s->count>254 || s->parameters<1)goto fail;
    csmReadCanvasInfo(s->m,&s->size,&s->center,&s->scale);
    if(s->size.X<=0 || s->size.Y<=0 || s->scale<=0)goto fail;
    int maxv=0;
    const int *counts=csmGetDrawableVertexCounts(s->m);
    for(int i=0;i<s->count;++i) if(counts[i]>maxv)maxv=counts[i];
    if(maxv<=0 || maxv>65535)goto fail;
    s->scratch=(Vertex*)malloc(sizeof(Vertex)*maxv);
    s->index=(int*)malloc(s->count*sizeof(int));
    if(!s->scratch||!s->index)goto fail;
    return s;
fail:
    ll_close(s);return NULL;
}
LLAPI int ll_count(Stage *s,int draw) {return draw?s->count:s->parameters;}
LLAPI const char *ll_id(Stage *s,int draw,int i) {
    if(i<0 || i>=ll_count(s,draw))return NULL;
    return draw?csmGetDrawableIds(s->m)[i]:csmGetParameterIds(s->m)[i];
}
LLAPI int ll_eval(Stage *s,const float *values,int n) {
    if(!s||!values||n!=s->parameters)return 0;
    float *dst=csmGetParameterValues(s->m);
    const float *lo=csmGetParameterMinimumValues(s->m), *hi=csmGetParameterMaximumValues(s->m);
    for(int i=0;i<n;i++) dst[i]=fminf(hi[i],fmaxf(lo[i],values[i]));
    csmResetDrawableDynamicFlags(s->m);
    csmUpdateModel(s->m);
    const int *order=csmGetRenderOrders(s->m);
    for(int i=0;i<s->count;i++)s->index[i]=-1;
    for(int i=0;i<s->count;i++){
        if(order[i]<0 || order[i]>=s->count || s->index[order[i]]>=0)return 0;
        s->index[order[i]]=i;
    }
    return 1;
}
LLAPI int ll_sample(Stage *s,int art,int v,float *out) {
    if(!s||!out||art<0 || art>=s->count)return 0;
    int n=csmGetDrawableVertexCounts(s->m)[art];
    if(v<0 || v>=n)return 0;
    csmVector2 pos=csmGetDrawableVertexPositions(s->m)[art][v];
    out[0]=pos.X;out[1]=pos.Y;out[2]=csmGetDrawableOpacities(s->m)[art];
    return n;
}

static inline Pixel lerp_px(Pixel a,Pixel b,unsigned t) {
    unsigned mask=0x00ff00ffu;
    unsigned x=(a&mask)*(256-t)+(b&mask)*t;
    unsigned y=((a>>8)&mask)*(256-t)+((b>>8)&mask)*t;
    return ((x>>8)&mask)|(y&~mask);
}
static inline Pixel modulate(Pixel a,int t) {
    const unsigned mask=0x00ff00ffu;
    return ((((a&mask)*t)>>8)&mask)|((((a>>8)&mask)*t)&~mask);
}
/* Accumulate from the nearest layer. A solid result never needs another
   texture sample. Divide by 255 with rounding to preserve an opaque edge. */
static inline Pixel behind(Pixel foreground, Pixel color, unsigned remaining) {
    const unsigned mask=0x00ff00ffu;
    unsigned x=(color&mask)*remaining+0x00800080u;
    unsigned y=((color>>8)&mask)*remaining+0x00800080u;
    x+=(x>>8)&mask;
    y+=(y>>8)&mask;
    return foreground+(((x>>8)&mask)|(y&~mask));
}
static inline Pixel bilinear(const Pixel *src,int pitch,unsigned u,unsigned v) {
    int x=(int)(u>>16), y=(int)(v>>16);
    unsigned fx=(u>>8)&255u,fy=(v>>8)&255u;
    const Pixel *p=src+y*pitch+x;
    return lerp_px(lerp_px(p[0],p[1],fx),lerp_px(p[pitch],p[pitch+1],fx),fy);
}
static inline int imin(int x,int y){return x<y?x:y;}
static inline int imax(int x,int y){return x>y?x:y;}
static inline int edge(float a){
    float r=a-.5f;
    int i=(int)r;
    return i+(r>(float)i);
}
static inline float intercept(const Vertex *a,const Vertex *b,float y){
    return a->x+(b->x-a->x)*((y-a->y)/(b->y-a->y));
}
/* Half open pixel-center intervals on both axes avoid double compositing
   shared edges. Interpolating UV at each fragment keeps ink inside its mesh. */
static void triangle(Pixel *frame,uint8_t *hit,int w,int h,const Pixel *atlas,int dim,
                     const Vertex *a,const Vertex *b,const Vertex *c,int alpha,int id) {
    const Vertex *tmp;
    if(a->y>b->y){tmp=a;a=b;b=tmp;}
    if(b->y>c->y){tmp=b;b=c;c=tmp;}
    if(a->y>b->y){tmp=a;a=b;b=tmp;}
    int top=imax(0,edge(a->y)),bottom=imin(h,edge(c->y));
    if(top>=bottom)return;
    float x1=b->x-a->x,y1=b->y-a->y,x2=c->x-a->x,y2=c->y-a->y;
    float area=x1*y2-x2*y1;
    if(fabsf(area)<.00001f)return;
    float inv=1.f/area;
    float du1=b->u-a->u, du2=c->u-a->u, dv1=b->v-a->v,dv2=c->v-a->v;
    float ux=(du1*y2-du2*y1)*inv,uy=(du2*x1-du1*x2)*inv;
    float vx=(dv1*y2-dv2*y1)*inv,vy=(dv2*x1-dv1*x2)*inv;
    /* Integer steps avoid float-to-int conversions per texel. If a fold
       projects to less than a pixel its slope may approach infinity, but
       no row can then need a *second* sample. */
    unsigned du=fabsf(ux)<32767.f ? (unsigned)(int)(ux*65536.f):0u;
    unsigned dv=fabsf(vx)<32767.f ? (unsigned)(int)(vx*65536.f):0u;
    unsigned limit=(unsigned)(dim-1)<<16;
    for(int row=top;row<bottom;++row){
        float y=(float)row+.5f;
        float p=intercept(a,c,y),q=y<b->y?intercept(a,b,y):intercept(b,c,y);
        int l=imax(0,edge(p<q?p:q)),r=imin(w,edge(p<q?q:p));
        if(l>=r)continue;
        /* Most rear hair, face and costume rows are completely covered. */
        while(l<r && (frame[row*w+l]>>24)==255)++l;
        if(l>=r)continue;
        while(r>l && (frame[row*w+r-1]>>24)==255)--r;
        float firstU=a->u+ux*(l+.5f-a->x)+uy*(y-a->y);
        float firstV=a->v+vx*(l+.5f-a->x)+vy*(y-a->y);
        if(!(firstU>=0 && firstV>=0 && firstU<dim && firstV<dim))continue;
        unsigned u=(unsigned)(firstU*65536.f),v=(unsigned)(firstV*65536.f);
        for(int i=row*w+l,end=row*w+r;i<end;++i,u+=du,v+=dv) {
            unsigned front=frame[i]>>24;
            if(front==255)continue;
            if(u>=limit||v>=limit)continue;
            Pixel color=bilinear(atlas,dim,u,v);
            if(alpha<256)color=modulate(color,alpha);
            unsigned al=color>>24;
            if(!al) continue;
            if(!hit[i] && al>=60)hit[i]=(uint8_t)id;
            frame[i]=front?behind(frame[i],color,255u-front):color;
        }
    }
}
/* UVs and the atlas are immutable for the lifetime of a mip level. Exclude
   empty space around hand-painted shapes once, including a generous border
   for bilinear reads. Positions, depth order and opacity are still live. */
static int build_spans(Stage *s,const Pixel **tex,int num,int dim) {
    const csmModel *m=s->m;
    const int *ti=csmGetDrawableTextureIndices(m), *nv=csmGetDrawableVertexCounts(m);
    const int *nt=csmGetDrawableIndexCounts(m);
    const unsigned short **tri=csmGetDrawableIndices(m);
    const csmVector2 **uv=csmGetDrawableVertexUvs(m);
    int capacity=0;
    for(int i=0;i<s->count;i++){
        if(nt[i]<0 || nt[i]%3 || nt[i]>10000000-capacity)return 0;
        capacity+=nt[i];
    }
    if(!s->visible)s->visible=(unsigned short*)malloc(sizeof(unsigned short)*capacity);
    if(!s->offsets)s->offsets=(int*)malloc(sizeof(int)*(s->count+1));
    if(!s->visible || !s->offsets)return 0;
    int used=0;
    s->atlas_dim=0;
    for(int i=0;i<s->count;i++){
        if(ti[i]<0 || ti[i]>=num || !tex[ti[i]])return 0;
        const Pixel *atlas=tex[ti[i]];
        s->offsets[i]=used;
        for(int k=nt[i]-3;k>=0;k-=3) {
            int left=dim,top=dim,right=0,bottom=0;
            for(int n=0;n<3;n++){
                int index=tri[i][k+n];
                if(index>=nv[i])return 0;
                csmVector2 p=uv[i][index];
                if(!(p.X>=0 && p.X<=1 && p.Y>=0 && p.Y<=1))return 0;
                int x=(int)(p.X*dim), y=(int)((1-p.Y)*dim);
                left=imin(left,x-2); right=imax(right,x+2);
                top=imin(top,y-2); bottom=imax(bottom,y+2);
            }
            int visible=0;
            for(int y=imax(top,0);!visible && y<=imin(bottom,dim-1);y++)
                for(int x=imax(left,0);x<=imin(right,dim-1);x++)
                    if(atlas[y*dim+x]>>24){visible=1;break;}
            if(visible){
                memcpy(s->visible+used,tri[i]+k,3*sizeof(unsigned short));
                used+=3;
            }
        }
    }
    s->offsets[s->count]=used;
    s->atlas_dim=dim;
    return 1;
}
LLAPI int ll_render(Stage *s,const Pixel **tex,int num,int dim,Pixel *frame,uint8_t *hit,int w,int h){
    if(!s||!tex||!frame||!hit||w<1||h<1||w>4096||h>4096||dim<4||dim>8192)return 0;
    memset(frame,0,w*h*4u);memset(hit,0,w*h);
    float xf=w/s->size.X, yf=h/s->size.Y;
    const csmModel *m=s->m;
    const float *alphas=csmGetDrawableOpacities(m);
    const int *ti=csmGetDrawableTextureIndices(m),*nv=csmGetDrawableVertexCounts(m);
    if(s->atlas_dim!=dim && !build_spans(s,tex,num,dim))return 0;
    const csmVector2 **xy=csmGetDrawableVertexPositions(m),**uv=csmGetDrawableVertexUvs(m);
    Vertex *v=s->scratch;
    for(int z=s->count-1;z>=0;--z){
        int i=s->index[z], a=(int)(alphas[i]*256.f+.5f);
        if(a<1)continue;
        if(ti[i]<0||ti[i]>=num || !tex[ti[i]])return 0;
        const Pixel *atlas=tex[ti[i]];
        for(int k=0;k<nv[i];k++){
            v[k].x=(xy[i][k].X*s->scale+s->center.X)*xf;
            v[k].y=(s->center.Y-xy[i][k].Y*s->scale)*yf;
            v[k].u=uv[i][k].X*dim-.5f;v[k].v=(1.f-uv[i][k].Y)*dim-.5f;
        }
        for(int k=s->offsets[i];k<s->offsets[i+1];k+=3){
            unsigned j=s->visible[k],l=s->visible[k+1],r=s->visible[k+2];
            triangle(frame,hit,w,h,atlas,dim,v+j,v+l,v+r,a,i+1);
        }
    }
    return 1;
}
