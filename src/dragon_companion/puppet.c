/* Native Qt texture renderer for the owner's two supplied turnarounds.
   The input is read-only. All distances are in the original drawing's units.
   Separate head, chest, forelock, arms, wings and tail weights share one mesh. */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

#if defined(_WIN32)
#define EXPORT __declspec(dllexport)
#else
#define EXPORT __attribute__((visibility("default")))
#endif

enum { W = 1000, H = 1216, TOP = 128, STEP = 10, NX = W / STEP + 1,
       NY = (H + STEP - 1) / STEP + 1 };
typedef uint32_t Pixel;
typedef struct { float x, y, u, v; } Vertex;

static float cut(float x) { return fmaxf(0.f, fminf(x, 1.f)); }
static float fade(float lo, float hi, float x) {
    float f = cut((x - lo) / (hi - lo));
    return f * f * (3.f - 2.f * f);
}
static float band(float a, float b, float c, float d, float x) {
    return fade(a,b,x) * (1 - fade(c,d,x));
}
static int low(Pixel c) {
    int b = c & 255, g = (c>>8)&255, r = (c>>16)&255;
    int k = b < g ? b : g;
    return r < k ? r : k;
}
static int white(Pixel c) {
    int b = c & 255, g = (c>>8)&255, r = (c>>16)&255;
    int k = b > g ? b : g;
    return low(c) > 221 && (r > k ? r : k) - low(c) < 20;
}
/* White is also used inside the character. Only traverse the connected exterior
   and the enclosed gaps between strands, wings and ankles. */
static void flood(Pixel *dst, int *fifo, int seed) {
    if (!white(dst[seed])) return;
    int head = 0, end = 1;
    fifo[0] = seed;
    dst[seed] = 0;
    while (head != end) {
        int i = fifo[head++], x = i % W;
        int neighbours[] = { x ? i - 1 : i, x+1<W ? i+1 : i,
            i>=W ? i-W : i, i<(H-1)*W ? i+W : i };
        for (int j=0;j<4;j++) {
            int k = neighbours[j];
            if (white(dst[k])) { dst[k] = 0; fifo[end++] = k; }
        }
    }
}

EXPORT int grid_size(void) { return NX * NY; }

EXPORT int build_view(const Pixel *source, int stride, Pixel *dst, int side,
                      int left, int right, int offset, int top, uint8_t *grid) {
    if (!source || !dst || !grid || left<0 || left>=right || right>stride ||
            side<0 || side>2 || (top!=128 && top!=90)) return 0;
    int *fifo = (int*)malloc(W * H * sizeof(int));
    if (!fifo) return 0;
    for (int v=0;v<H;v++) {
        for (int u=0;u<W;u++) {
            int x = u + offset;
            dst[v*W+u] = (x < left || x >= right) ?
                0xffffffffu : source[(top+v)*stride+x] | 0xff000000u;
        }
    }
    flood(dst, fifo, 0);
    const int normal[][2] = {
        {496,1252},{504,1202},{121,824},{864,810},{195,1015},{835,1029},
        {1150,874},{1590,969},{1241,1222},{1316,1222},{1477,1052},
        {1798,1002},{2422,1032},{2455,850},{1784,857},{2080,1254},{2150,1254},{-1,0}
    };
    const int empty[][2] = {
        {449,1201},{448,1143},{71,783},{818,762},{129,639},{781,654},
        {1080,803},{1570,801},{1256,1185},{1710,785},{2377,790},{2060,1215},{-1,0}
    };
    const int (*gaps)[2] = top==90 ? empty : normal;
    for (int j=0;gaps[j][0]>=0;j++) {
        int u = gaps[j][0] - offset, v = gaps[j][1] - top;
        if (u>0 && u<W && v>=0 && v<H && low(dst[v*W+u]) >= 253) flood(dst, fifo, v*W+u);
    }
    free(fifo);
    /* Matte compensation at the outside edge only. */
    for (int i=W+1;i<W*(H-1)-1;i++) {
        if (!dst[i] || (dst[i+1] && dst[i-1] && dst[i-W] && dst[i+W])) continue;
        Pixel c = dst[i];
        int edge = (low(c)-49)*244/202;
        if (edge<=0 || edge>=230) continue;
        unsigned r = ((c>>16)&255)-edge, g = ((c>>8)&255)-edge, b = (c&255)-edge;
        dst[i] = (uint32_t)(255-edge)<<24 | r<<16 | g<<8 | b;
    }
    /* Mark nonempty cells and their four vertices once per viewing angle.
       Include the edge texels required for bilinear interpolation. */
    memset(grid,0,NX * NY);
    for (int v=0; v<H-1; v+=STEP) {
        for (int u=0; u<W-1; u+=STEP) {
            int active=0;
            for (int y=v;y<=v+STEP && y<H && !active;y++)
                for (int x=u;x<=u+STEP && x<W;x++)
                    if (dst[y*W+x]) { active=1; break; }
            if (!active) continue;
            int k = v/STEP*NX + u/STEP;
            grid[k] |= 3; grid[k+1] |= 2;
            grid[k+NX] |= 2; grid[k+NX+1] |= 2;
        }
    }
    return 1;
}

static inline Pixel mix(Pixel p, Pixel q, unsigned f) {
    const unsigned mask = 0x00ff00ff;
    unsigned a = ((p & mask) * (256-f) + (q & mask) * f);
    unsigned b = (((p>>8) & mask) * (256-f) + ((q>>8) & mask) * f);
    return ((a >> 8) & mask) | (b & ~mask);
}

typedef struct {
    float roll, yaw, pitch, nod, body, breath, wing, tail, locks, left, right, kick,
          gx, gy, lidL, lidR, happy, blush, voice, pout, forelock, tassel, hold, quill,
          depleted, drip, dab;
} Channels;

typedef struct {
    const Pixel *tex;
    Pixel *out;
    int sw, sh, side;
    float sx, sy, c, s, cy, syaw, cp, sp, cb, sb;
    const Channels *q;
} Frame;

/* Project a weighted 3D head cap and two outboard wing joints. Projection is
   orthographic to preserve the drawing when all joint angles are neutral. */
static Vertex pose(const Frame *f, float u, float v) {
    const Channels *q = f->q;
    float x = u - 500.f, a = fabsf(x), y = v + TOP, side = x<0 ? -1.f : 1.f;
    float cx = f->side==1 ? -27.f : 0.f;
    float dx = x-cx, dy = y-696;
    float head = 1 - fade(777, 966 - 120*fade(170,365,a),y);
    float z = 226.f * sqrtf(fmaxf(0,1 - dx*dx/157000.f - (y-566)*(y-566)/139000.f));
    float faceX = dx*f->cy + z*f->syaw;
    float faceY = dy*f->cp + (z*f->cy - dx*f->syaw)*f->sp;
    float rx = (faceX*f->c - faceY*f->s - dx) * head;
    float ry = (faceY*f->c + faceX*f->s - dy + q->nod) * head;
    float loose = fade(220,371,a) * band(526,785,988,1150,y);
    rx += loose*q->locks;
    float lock = (1 - fade(234,308,y)) * (1 - fade(70,164,fabsf(x-(f->side==1?-20:0))));
    rx += lock * q->forelock;
    if (f->side == 0) {
        float iris = q->depleted ? 0 : (1 - fade(29,62, fabsf(a-106))) * band(650,678,724,755,y);
        rx += q->gx * 6.4f * iris;
        ry += q->gy * 3.1f * iris;
        float tassel = (1-fade(15,42,fabsf(x-270))) * band(610,763,790,813,y);
        rx += tassel*q->tassel;
    }
    if (q->depleted && f->side != 2) {
        /* The inked drops are part of the second drawing. Leave the white
           eyes intact, flex each drop locally, and shorten it under a tissue. */
        float centre = f->side == 1 ? -205.f : x<0 ? -28.f : 43.f;
        float amount = (1 - fade(9,24,fabsf(x-centre))) * band(731,766,768,790,y);
        float swing = (x<0 ? q->drip : -q->drip);
        rx += amount * (swing * 3.f - q->roll*31.f);
        ry += amount * (swing * 4.1f - 16.f * q->dab);
    }
    float wing = fade(225,416,a) * band(780,879,963,1034,y);
    float span = a-217;
    rx -= side * wing * span * q->wing*q->wing*.49f;
    ry += wing * span * q->wing;
    float tx = f->side == 1 ? -x : x;
    float tail = fade(1045,1140,y) * fade(191,387,-tx);
    rx -= (f->side == 1 ? -1.f : 1.f) * (y-1210) * q->tail * tail;
    ry += (tx+220) * q->tail * tail;
    if (f->side==0) {
        float arm = band(116,173,208,270,a) * band(891,986,1057,1137,y);
        float swing = side<0 ? q->left : q->right;
        rx -= side * arm * ((y-893) * swing + q->hold * 47);
        ry -= arm * (q->hold * 31 + swing * swing * 50);
        if (side>0) rx += q->quill*arm;
    }
    float hem = fade(1085,1245,y);
    rx += side * hem * q->kick * (1-fade(125,186,a));
    rx += q->locks * .53f * hem * band(124,186,280,358,a);
    float b = (1-fade(900,1260,y));
    ry += q->breath*b;
    float reach = (1-fade(1010,1250,y));
    rx += ((f->cb-1)*x - f->sb*(y-1025))*reach;
    ry += (f->sb*x + (f->cb-1)*(y-1025))*reach;
    Vertex r = {(x+640+rx)*f->sx, (y-64+ry)*f->sy, u, v};
    return r;
}

/* Eyelids follow the painted lash line. The open eye is sampled unchanged. */
static inline Pixel expression(const Channels *q, Pixel pix, float x, float y) {
    if (q->blush > 0 && y>725) {
        float a = (fabsf(x-494)-128)/47.f, b = (y-766)/24.f;
        float f = cut(1 - (a*a+b*b));
        if (f>0) pix = mix(pix, 0xffff879au, (unsigned)(92*q->blush*f*f));
    }
    if (y>772 && y<802 && x>475 && x<512 && (q->voice>.02f || q->happy>0 || q->pout>0)) {
        float dx = (x - 494.f)/10.f;
        float dy = y - 784;
        float h = 2.45f + q->voice*6;
        float mid = (q->happy > 0 ? 2.f : -2.f) * (1 - dx*dx);
        if (fabsf(dx)<1.2f && fabsf(dy)<10) {
            pix = mix(pix, 0xfffff2edu, (unsigned)(253*band(-13,-7,7,12,dy)));
            float d = dx*dx+(dy-mid)*(dy-mid)/(h*h);
            if (d<1.4f)
                pix = mix(pix, dy>1 && h>5 ? 0xfff89193u : 0xffc5666eu, (unsigned)(254*cut((1.4f-d)*2.4f)));
        }
    }
    if (y<633 || y>756 || (x>439 && x<545)) return pix;
    int l = x<494;
    float lid = l ? q->lidL : q->lidR;
    if (lid<.018f) return pix;
    float b = l ? (x-291.f)/146.f : (698.f-x)/151.f;
    if (b<0 || b>1) return pix;
    float yy = y + (l?0.f:6.f);
    float upper = 645 + 80 * (b-.55f)*(b-.55f);
    float hair = 0;
    if (l) {
        if (x>332 && x<354) hair = 651 - fabsf(x-351)*1.85f;
        if (x>406) hair = 618+1.59f*(x-406);
    } else {
        if (x<583) hair = 664-(x-549)*1.81f;
        if (x>619 && x<666) hair = 644-fabsf(x-638)*1.1f;
    }
    float lower = l ? fminf(754,678+2.55f*(x-299)) : fminf(754,673+2.32f*(690-x));
    float begin = fmaxf(upper-10, hair);
    if (b<.19f) begin=fmaxf(begin, 677-195*b);
    if (!l && b<.19f) begin-=5;
    if (l && x>331 && x<353 && yy<=646) return pix;
    float wipe = fade(begin-3,begin+1,yy) * (1-fade(lower,lower+3,yy));
    float tilt = (b-.5f)*(b-.5f);
    float end = 725 + 6*b - 109*tilt - q->happy*(28-190*tilt);
    float line = (upper+8)*(1-lid) + end*lid;
    float width = (7.5f-lid*3.2f) * band(.08f,.28f,.78f,.985f,b) + 1;
    float closed = (1-fade(line-2,line+3,yy)) + fade(.67f,.97f,lid);
    if (wipe>0) {
        Pixel skin = mix(0xfffdf3efu, 0xfffde6e0u, (unsigned)(band(.1f,.3f,.5f,.91f,b)*fade(717,765,yy)*255));
        float coverage = cut(closed) * wipe * fade(.02f,.25f,lid);
        pix = mix(pix, skin, (unsigned)(coverage*256));
        float lash = 1-fade(width-1,width+1, fabsf(yy-line));
        lash *= band(.084f,.098f,.979f,.989f,b);
        if (b>.106f && b<.22f && yy>line)
            lash = fmaxf(lash, (1-fade(1,3,fabsf(yy-line-22+105*b)))*lid);
        pix = mix(pix, 0xff493142u, (unsigned)(lash*wipe*fade(0,.22f,lid)*256));
    }
    return pix;
}

static inline void triangle(const Frame *f, Vertex a, Vertex b, Vertex c) {
    float bx=b.x-a.x, by=b.y-a.y, cx=c.x-a.x, cy=c.y-a.y;
    float det = bx*cy-by*cx;
    if (det <= .00001f) return;
    float uy = (bx*(c.u-a.u)-cx*(b.u-a.u))/det;
    float ux = (cy*(b.u-a.u)-by*(c.u-a.u))/det;
    float vy = (bx*(c.v-a.v)-cx*(b.v-a.v))/det;
    float vx = (cy*(b.v-a.v)-by*(c.v-a.v))/det;
    int minx=(int)fmaxf(0, fminf(a.x,fminf(b.x,c.x)));
    int maxx=(int)fminf(f->sw-1, fmaxf(a.x,fmaxf(b.x,c.x)));
    int miny=(int)fmaxf(0, fminf(a.y,fminf(b.y,c.y)));
    int maxy=(int)fminf(f->sh-1, fmaxf(a.y,fmaxf(b.y,c.y)));
    for(int y=miny;y<=maxy;y++) {
        float dy = y+.5f-a.y;
        for(int x=minx;x<=maxx;x++) {
            float dx = x+.5f-a.x;
            float lb=cy*dx-cx*dy, lc=bx*dy-by*dx;
            if (lb<-.0003f || lc<-.0003f || lb+lc>det+.0003f) continue;
            float u = a.u + dx*ux + dy*uy, v = a.v + dx*vx + dy*vy;
            if (u<0 || u>=W-1 || v<0 || v>=H-1) continue;
            int ix=(int)u, iy=(int)v;
            const Pixel *tex=f->tex + iy*W + ix;
            unsigned s=(unsigned)((u-ix)*256), t=(unsigned)((v-iy)*256);
            Pixel col = mix(mix(tex[0],tex[1],s),mix(tex[W],tex[W+1],s),t);
            if (!f->side && !f->q->depleted && v>=503 && v<=680 && u>285 && u<710)
                col=expression(f->q,col,u,v+TOP);
            f->out[y*f->sw+x]=col;
        }
    }
}

static Frame setup(const Pixel *tex, Pixel *out, int width, int height, int side, const Channels *q) {
    Frame f = {tex,out,width,height,side,width/1280.f,height/1360.f,
        cosf(q->roll),sinf(q->roll),cosf(q->yaw),sinf(q->yaw),
        cosf(q->pitch),sinf(q->pitch),cosf(q->body),sinf(q->body),q};
    return f;
}

EXPORT void anchor_point(int side, const Channels *q, float u, float v, float *point) {
    Frame f = setup(NULL,NULL,1280,1360,side,q);
    Vertex a = pose(&f,u,v);
    point[0] = a.x; point[1] = a.y;
}

EXPORT int draw_view(const Pixel *tex, Pixel *out, int width, int height, int side,
                     const Channels *q, const uint8_t *grid) {
    if (!tex || !out || !q || !grid || width<=0 || height<=0 || width>3072 || height>3072) return 0;
    Frame f = setup(tex,out,width,height,side,q);
    memset(out,0,(size_t)width*height*sizeof(Pixel));
    Vertex row[NX], prev[NX];
    for (int y=0; y<H+STEP; y+=STEP, grid+=NX) {
        for(int j=0;j<NX;j++)
            if (grid[j]&2) row[j]=pose(&f,(float)(j*STEP),(float)(y<H?y:H-1));
        if (y) {
            for (int j=1; j<NX; j++) {
                if (!(grid[j-NX-1]&1)) continue;
                triangle(&f,prev[j-1],prev[j],row[j]);
                triangle(&f,prev[j-1],row[j],row[j-1]);
            }
        }
        memcpy(prev,row,sizeof row);
    }
    return 1;
}
