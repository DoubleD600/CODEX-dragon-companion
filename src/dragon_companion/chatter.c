/* A native port of hakihakii/bibibobo (MIT, copyright 2026 hakihakii
 * (Lumoswitch)). See third_party/bibibobo-LICENSE.txt. Only runs for spoken
 * syllables. It does not start a device or a thread. */
#include <stdint.h>
#include <math.h>
#ifdef _WIN32
#define API __declspec(dllexport)
#else
#define API __attribute__((visibility("default")))
#endif
#define TAU 6.283185307179586
#define RATE 24000
typedef struct { double f, lp, bp, q; } Resonator;

static inline double formant(Resonator *f, double in) {
    double hi = in - f->lp - f->bp / f->q;
    f->bp += f->f * hi;
    f->lp += f->f * f->bp;
    return f->bp;
}

API void ll_chirp(float *out, int len, int offset, double midi, double dur,
                  double attack, double glide, double a, double b, double gain) {
    if (!out || offset < 0 || offset >= len || !(dur > 0 && dur < 1)) return;
    int n = (int)(dur * RATE);
    if (n > len - offset) n = len - offset;
    Resonator f1={2*sin(TAU*.5*fmin(a, RATE/6.)/RATE),0,0,4};
    Resonator f2={2*sin(TAU*.5*fmin(b, RATE/6.)/RATE),0,0,5};
    double phase = 0.;
    for (int i=0;i<n;i++) {
        double x=i/(double)RATE;
        double note=midi + glide*x/dur + attack*exp(-30*x);
        double dt=(440./RATE)*exp2((note-69)/12.)*(1.+.012*sin(TAU*6*x));
        phase+=dt;
        if (phase>=1) phase-=1;
        double value=2*phase-1;
        if (phase<dt) {
            double t=phase/dt;
            value-=2*t-t*t-1;
        } else if (phase>1-dt) {
            double t=(phase-1)/dt;
            value-=t*t+2*t+1;
        }
        double env=fmin(1.,x*200)*fmin(1.,(dur-x)*40);
        out[offset+i]+=(float)((formant(&f1,value)+.7*formant(&f2,value))*env*gain);
    }
}
API void ll_chirp_pcm(const float *in, int16_t *out, int count) {
    for (int i=0;i<count;i++) out[i]=(int16_t)floor(tanh(in[i]*2.4)*32767.+.5);
}
API void ll_voice_gain(int16_t *out,int samples,int percent) {
    if (percent<0 || percent>=100) return;
    for (int i=0;i<samples;i++) out[i]=(int16_t)((int)out[i]*percent/100);
}
