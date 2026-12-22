/* Small native adapter to the installed Windows speech service. Own one
   ISpVoice per active worker and release the apartment as soon as it's idle. */
#ifdef _WIN32
#define COBJMACROS
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <objbase.h>
#include <initguid.h>
#include <sapi.h>
#define VOICE_API __declspec(dllexport)
/* Select an installed Mandarin voice on this instance only. If none is
   available leave the operating system's default in place. */
static void select_language(ISpVoice *speaker) {
    ISpObjectTokenCategory *category=NULL;
    IEnumSpObjectTokens *voices=NULL;
    ISpObjectToken *token=NULL;
    ULONG found=0;
    if(FAILED(CoCreateInstance(&CLSID_SpObjectTokenCategory,NULL,CLSCTX_INPROC_SERVER,
                              &IID_ISpObjectTokenCategory,(void**)&category)))return;
    if(SUCCEEDED(ISpObjectTokenCategory_SetId(category,
                L"HKEY_LOCAL_MACHINE\\SOFTWARE\\Microsoft\\Speech\\Voices",FALSE)) &&
       SUCCEEDED(ISpObjectTokenCategory_EnumTokens(category,L"Language=804",L"Gender=Female",&voices)) &&
       voices && IEnumSpObjectTokens_Next(voices,1,&token,&found)==S_OK && found && token) {
        ISpVoice_SetVoice(speaker,token);
    }
    if(token)ISpObjectToken_Release(token);
    if(voices)IEnumSpObjectTokens_Release(voices);
    ISpObjectTokenCategory_Release(category);
}
VOICE_API ISpVoice *ll_voice_open(void) {
    if (FAILED(CoInitializeEx(NULL, COINIT_MULTITHREADED))) return NULL;
    ISpVoice *speaker=NULL;
    HRESULT r=CoCreateInstance(&CLSID_SpVoice,NULL,CLSCTX_INPROC_SERVER,
                               &IID_ISpVoice,(void**)&speaker);
    if (FAILED(r)) { CoUninitialize(); return NULL; }
    select_language(speaker);
    return speaker;
}
VOICE_API void ll_voice_volume(ISpVoice *speaker, int level) {
    if(speaker && level>=0 && level<=100) ISpVoice_SetVolume(speaker,(USHORT)level);
}
VOICE_API int ll_voice_speak(ISpVoice *speaker,const WCHAR *text) {
    if (!speaker) return 0;
    return SUCCEEDED(ISpVoice_Speak(speaker,text,
        SPF_ASYNC|SPF_PURGEBEFORESPEAK|SPF_IS_NOT_XML,NULL));
}
VOICE_API int ll_voice_busy(ISpVoice *speaker) {
    if (!speaker) return 0;
    HRESULT result = ISpVoice_WaitUntilDone(speaker,0);
    return FAILED(result) ? -1 : result==S_FALSE;
}
VOICE_API void ll_voice_close(ISpVoice *speaker) {
    if (!speaker) return;
    ISpVoice_Speak(speaker,NULL,SPF_PURGEBEFORESPEAK,NULL);
    ISpVoice_Release(speaker);
    CoUninitialize();
}
#endif
