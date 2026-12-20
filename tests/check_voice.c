/* Windows only. Redirect output to an in-memory IStream before permitting
   synthesis. Never play a test tone or change the user's volume. */
#include <stdio.h>
#include "../src/dragon_companion/voice.c"

int main(void) {
    ISpVoice *voice=ll_voice_open();
    if(!voice) return 1;
    IStream *memory=NULL;
    ISpStream *sink=NULL;
    ISpStreamFormat *format=NULL;
    WAVEFORMATEX *native=NULL;
    GUID id;
    HRESULT hr=CreateStreamOnHGlobal(NULL, TRUE, &memory);
    int status=2;
    if(FAILED(hr))goto done;
    hr=CoCreateInstance(&CLSID_SpStream,NULL,CLSCTX_INPROC_SERVER,
                        &IID_ISpStream,(void**)&sink);
    if(FAILED(hr))goto done;
    hr=ISpVoice_GetOutputStream(voice,&format);
    if(FAILED(hr))goto done;
    hr=ISpStreamFormat_GetFormat(format,&id,&native);
    if(FAILED(hr))goto done;
    WAVEFORMATEX fmt={WAVE_FORMAT_PCM,1,22050,44100,2,16,0};
    hr=ISpStream_SetBaseStream(sink,memory,&id,&fmt);
    if(FAILED(hr))goto done;
    hr=ISpVoice_SetOutput(voice,(IUnknown*)sink,FALSE);
    if(FAILED(hr))goto done;
    if(!ll_voice_speak(voice,L"\u9f99\u9f99\uff0c\u4f60\u597d\u3002"))goto done;
    hr=ISpVoice_WaitUntilDone(voice,10000);
    if(hr!=S_OK || ll_voice_busy(voice))goto done;
    STATSTG info;
    hr=IStream_Stat(memory,&info,STATFLAG_NONAME);
    if(FAILED(hr) || info.cbSize.QuadPart<=128)goto done;
    HGLOBAL raw;
    hr=GetHGlobalFromStream(memory,&raw);
    if(FAILED(hr))goto done;
    const short *samples=(const short*)GlobalLock(raw);
    if(!samples)goto done;
    int peak=0;
    for(ULONGLONG i=0;i<info.cbSize.QuadPart/2;i++) {
        int value=samples[i];
        if(value<0)value=-value;
        if(value>peak)peak=value;
    }
    GlobalUnlock(raw);
    printf("in-memory, mono PCM, 22050 Hz, %llu bytes, peak %d\n",
           (unsigned long long)info.cbSize.QuadPart,peak);
    status=peak>0?0:3;
done:
    if(status) fprintf(stderr,"Speech probe failed (0x%08lx)\n",(unsigned long)hr);
    if(native)CoTaskMemFree(native);
    if(format)ISpStreamFormat_Release(format);
    if(sink)ISpStream_Release(sink);
    if(memory)IStream_Release(memory);
    ll_voice_close(voice);
    return status;
}
