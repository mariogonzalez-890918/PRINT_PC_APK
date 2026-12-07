/* Shared XP / Windows 7 native client, no Python or .NET runtime. */
#define WINVER 0x0501
#define _WIN32_WINNT 0x0501
#ifdef PT_WIN7
#define PT_TARGET_A "Windows 7"
#define PT_TARGET_W L"Windows 7"
#define PT_PROFILE_W L"JADPrintWin7"
#define PT_MUTEX_W L"PRINTER-TAB-Windows7-Client"
#define PT_AGENT_A "PRINTER-TAB-Windows7/0.1"
#else
#define PT_TARGET_A "XP"
#define PT_TARGET_W L"XP"
#define PT_PROFILE_W L"JADPrintXP"
#define PT_MUTEX_W L"PRINTER-TAB-XP-Client"
#define PT_AGENT_A "PRINTER-TAB-XP/0.2"
#endif
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <wchar.h>
#include <ctype.h>
#include "../vendor/cjson/cJSON.h"
#define LIMIT (25*1024*1024)
#define WM_LOG (WM_APP+1)
#define WM_PRINTERS (WM_APP+2)
#define WM_STATE (WM_APP+3)
#define IMPORT __declspec(dllimport)
#define CP_UTF8 65001
IMPORT int WINAPI MultiByteToWideChar(UINT,DWORD,LPCSTR,int,LPWSTR,int);
IMPORT int WINAPI WideCharToMultiByte(UINT,DWORD,LPCWSTR,int,LPSTR,int,LPCSTR,LPBOOL);
typedef HANDLE HINET;
IMPORT HINET WINAPI InternetOpenA(LPCSTR,DWORD,LPCSTR,LPCSTR,DWORD);
IMPORT HINET WINAPI InternetConnectA(HINET,LPCSTR,WORD,LPCSTR,LPCSTR,DWORD,DWORD,DWORD);
IMPORT HINET WINAPI HttpOpenRequestA(HINET,LPCSTR,LPCSTR,LPCSTR,LPCSTR,LPCSTR*,DWORD,DWORD);
IMPORT BOOL WINAPI HttpSendRequestA(HINET,LPCSTR,DWORD,LPVOID,DWORD);
IMPORT BOOL WINAPI HttpQueryInfoA(HINET,DWORD,LPVOID,LPDWORD,LPDWORD);
IMPORT BOOL WINAPI InternetReadFile(HINET,LPVOID,DWORD,LPDWORD);
IMPORT BOOL WINAPI InternetSetOptionA(HINET,DWORD,LPVOID,DWORD);
IMPORT BOOL WINAPI InternetCloseHandle(HINET);
IMPORT BOOL WINAPI EnumPrintersW(DWORD,LPWSTR,DWORD,LPBYTE,DWORD,LPDWORD,LPDWORD);
IMPORT HRESULT WINAPI CoCreateGuid(GUID*);
IMPORT int WINAPI StringFromGUID2(const GUID*,LPWSTR,int);
IMPORT HRESULT WINAPI SHGetFolderPathW(HWND,int,HANDLE,DWORD,LPWSTR);
typedef struct {DWORD cbData; BYTE *pbData;} BLOB;
IMPORT BOOL WINAPI CryptProtectData(BLOB*,LPCWSTR,BLOB*,PVOID,PVOID,DWORD,BLOB*);
IMPORT BOOL WINAPI CryptUnprotectData(BLOB*,LPWSTR*,BLOB*,PVOID,PVOID,DWORD,BLOB*);
typedef struct {LPWSTR name,server;DWORD attributes;} PRINTER4;
typedef struct {DWORD size;HWND owner;HINSTANCE instance;LPCWSTR filter;LPWSTR custom;DWORD maxCustom,index;LPWSTR file;DWORD maxFile;LPWSTR title;DWORD maxTitle;LPCWSTR dir,caption;DWORD flags;WORD offset,extension;LPCWSTR defExt;LPARAM data;LPVOID hook;LPCWSTR templateName;LPVOID reserved;DWORD reserved2,flagsEx;} OPENFILE;
IMPORT BOOL WINAPI GetOpenFileNameW(OPENFILE*);
static HWND win,logbox,statusbox,emailbox,codebox,namebox,remoteBox,filebox,routebox;
static WCHAR home[MAX_PATH],root[MAX_PATH],chosen[MAX_PATH];
static volatile LONG task,running,quit;
static char inputEmail[240],inputCode[8300],inputName[400],inputRoute[260],selectedId[40];
static char remoteIds[200][40];static int remoteCount;
static cJSON *config;
static HANDLE wakeEvent;
static DWORD httpStatus;
static int routeVerbose;
static char activeRoute[260];
static char lastError[800];
static WCHAR* wide(const char *s){int n=MultiByteToWideChar(CP_UTF8,0,s,-1,0,0);WCHAR*w=(WCHAR*)calloc(n+1,2);if(w)MultiByteToWideChar(CP_UTF8,0,s,-1,w,n);return w;}
static char* utf8(const WCHAR*w){int n=WideCharToMultiByte(CP_UTF8,0,w,-1,0,0,0,0);char*s=(char*)calloc(n+1,1);if(s)WideCharToMultiByte(CP_UTF8,0,w,-1,s,n,0,0);return s;}
static char* str(cJSON*j,const char*k){cJSON*v=cJSON_GetObjectItemCaseSensitive(j,k);return cJSON_IsString(v)?v->valuestring:"";}
static void set(cJSON*j,const char*k,const char*v){cJSON_DeleteItemFromObjectCaseSensitive(j,k);cJSON_AddStringToObject(j,k,v);}
static void logmsg(const char*s){char*p=(char*)malloc(strlen(s)+1);if(!p)return;strcpy(p,s);if(!PostMessage(win,WM_LOG,0,(LPARAM)p))free(p);}
static void path(WCHAR*out,const WCHAR*name){lstrcpyW(out,home);lstrcatW(out,L"\\");lstrcatW(out,name);}
static BYTE* readfile(const WCHAR*name,DWORD*size,DWORD max){HANDLE f=CreateFileW(name,GENERIC_READ,FILE_SHARE_READ,0,OPEN_EXISTING,0,0);DWORD hi=0,n,got=0;BYTE*b;if(f==INVALID_HANDLE_VALUE)return 0;n=GetFileSize(f,&hi);if(hi||n>max){CloseHandle(f);return 0;}b=(BYTE*)calloc(n+1,1);if(!b){CloseHandle(f);return 0;}if(!ReadFile(f,b,n,&got,0)||got!=n){free(b);b=0;}CloseHandle(f);*size=n;return b;}
static int writefile(const WCHAR*name,const void*data,DWORD n){WCHAR tmp[MAX_PATH];HANDLE f;DWORD wrote;int ok;if(lstrlenW(name)>MAX_PATH-8)return 0;lstrcpyW(tmp,name);lstrcatW(tmp,L".new");f=CreateFileW(tmp,GENERIC_WRITE,0,0,CREATE_ALWAYS,0,0);if(f==INVALID_HANDLE_VALUE)return 0;ok=WriteFile(f,data,n,&wrote,0)&&wrote==n&&FlushFileBuffers(f);CloseHandle(f);if(ok)ok=MoveFileExW(tmp,name,MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH);if(!ok)DeleteFileW(tmp);return ok;}
static int exists(const WCHAR*name){WCHAR p[MAX_PATH];path(p,name);return GetFileAttributesW(p)!=INVALID_FILE_ATTRIBUTES;}
static int savejson(const WCHAR*name,cJSON*j){WCHAR p[MAX_PATH];char*s=cJSON_PrintUnformatted(j);int ok;path(p,name);if(!s)return 0;ok=writefile(p,s,strlen(s));free(s);return ok;}
static cJSON* loadjson(const WCHAR*name){WCHAR p[MAX_PATH];DWORD n;BYTE*b;cJSON*j;path(p,name);b=readfile(p,&n,100000);if(!b)return 0;j=cJSON_Parse((char*)b);free(b);return j;}
static void erase(const WCHAR*name){WCHAR p[MAX_PATH];path(p,name);DeleteFileW(p);}
static int saveconfig(cJSON*j){BLOB in,out;char*s=cJSON_PrintUnformatted(j);WCHAR p[MAX_PATH];int ok;if(!s)return 0;in.cbData=strlen(s);in.pbData=(BYTE*)s;memset(&out,0,sizeof out);if(!CryptProtectData(&in,L"PRINTER-TAB " PT_TARGET_W L"",0,0,0,1,&out)){free(s);return 0;}path(p,L"cuenta.dat");ok=writefile(p,out.pbData,out.cbData);LocalFree(out.pbData);free(s);return ok;}
static cJSON* loadconfig(void){WCHAR p[MAX_PATH];DWORD n;BYTE*b;BLOB in,out;cJSON*j=0;path(p,L"cuenta.dat");b=readfile(p,&n,100000);if(!b)return 0;in.pbData=b;in.cbData=n;memset(&out,0,sizeof out);if(CryptUnprotectData(&in,0,0,0,0,1,&out)){char*s=(char*)calloc(out.cbData+1,1);if(s){memcpy(s,out.pbData,out.cbData);j=cJSON_Parse(s);free(s);}LocalFree(out.pbData);}free(b);return j;}
static char* b64(const BYTE*data,DWORD n){static const char*t="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";DWORD i,o=0;char*out=(char*)malloc((n+2)/3*4+1);if(!out)return 0;for(i=0;i<n;i+=3){unsigned v=((unsigned)data[i]<<16)|(i+1<n?(unsigned)data[i+1]<<8:0)|(i+2<n?data[i+2]:0);out[o++]=t[v>>18];out[o++]=t[(v>>12)&63];out[o++]=i+1<n?t[(v>>6)&63]:'=';out[o++]=i+2<n?t[v&63]:'=';}out[o]=0;return out;}
static char* unbase(const char*s){unsigned acc=0;int bits=0;size_t i,n=strlen(s),o=0;char*b;if(n>8192)return 0;b=(char*)calloc(n+1,1);if(!b)return 0;for(i=0;i<n;i++){char c=s[i];int v;if(c=='=')break;if(c>='A'&&c<='Z')v=c-'A';else if(c>='a'&&c<='z')v=c-'a'+26;else if(c>='0'&&c<='9')v=c-'0'+52;else if(c=='-'||c=='+')v=62;else if(c=='_'||c=='/')v=63;else if(c=='\r'||c=='\n'||c==' ')continue;else{free(b);return 0;}acc=(acc<<6)|v;bits+=6;if(bits>=8){bits-=8;b[o++]=(char)(acc>>bits);}}b[o]=0;return b;}
static int address(const char*url,char*host,WORD*port){const char*p,*q;size_t n;int value=8765;if(strncmp(url,"http://",7)){strcpy(lastError,"" PT_TARGET_A " usa una ruta HTTP por LAN/VPN. Agrega esa ruta al servidor; no se desactiva TLS ni certificados.");return 0;}p=url+7;if(strpbrk(p,"/\\@?#\r\n "))return 0;q=strchr(p,':');n=q?(size_t)(q-p):strlen(p);if(!n||n>240)return 0;memcpy(host,p,n);host[n]=0;if(q){const char*z=q+1;if(!*z)return 0;value=0;while(*z){if(*z<'0'||*z>'9')return 0;value=value*10+(*z++-'0');if(value>65535)return 0;}}else value=80;if(value<1)return 0;*port=(WORD)value;return 1;}
static BYTE* http(const char*url,const char*method,const char*endpoint,const BYTE*body,DWORD size,const char*token,const char*extra,DWORD*outlen){char host[250],headers[5000],resource[180];WORD port;HINET session=0,connection=0,request=0;DWORD connectTimeout=5000,timeout=20000,retries=0,status=0,cb=4,got=0,used=0;const char*stage="abrir red";BYTE*data=0;int ok=0;httpStatus=0;if(!address(url,host,&port)){if(!lastError[0])strcpy(lastError,"Ruta HTTP inv\303\241lida.");return 0;}if(strlen(endpoint)>150)return 0;sprintf(resource,"/api/%s",endpoint);session=InternetOpenA(PT_AGENT_A,1,0,0,0);if(!session)goto end;InternetSetOptionA(session,2,&connectTimeout,4);InternetSetOptionA(session,3,&retries,4);InternetSetOptionA(session,5,&timeout,4);InternetSetOptionA(session,6,&timeout,4);stage="conectar al servidor";connection=InternetConnectA(session,host,port,0,0,3,0,0);if(!connection)goto end;request=HttpOpenRequestA(connection,method,resource,"HTTP/1.1",0,0,0x84000000|0x00200000|0x00080000|0x00040000,0);if(!request)goto end;strcpy(headers,extra?extra:"Content-Type: application/json\r\n");if(token&&*token){if(strlen(token)>180)goto end;strcat(headers,"Authorization: Bearer ");strcat(headers,token);strcat(headers,"\r\n");}stage="enviar solicitud";if(!HttpSendRequestA(request,headers,strlen(headers),(LPVOID)body,size))goto end;stage="recibir encabezados";if(!HttpQueryInfoA(request,19|0x20000000,&status,&cb,0))goto end;httpStatus=status;if(status>=300&&status<400){strcpy(lastError,"El servidor redirige la solicitud. Usa su direcci\303\263n HTTP directa por LAN/VPN.");goto end;}data=(BYTE*)malloc(LIMIT+1048577);if(!data)goto end;stage="leer respuesta";for(;;){if(used>=LIMIT+1048576){strcpy(lastError,"Respuesta del servidor demasiado grande.");goto end;}if(!InternetReadFile(request,data+used,min(32768,LIMIT+1048576-used),&got))goto end;if(!got)break;used+=got;}data[used]=0;if(status<200||status>=300){cJSON*j=cJSON_Parse((char*)data);const char*e=str(j,"error");_snprintf(lastError,sizeof(lastError)-1,"HTTP %lu: %.500s",status,*e?e:"Solicitud rechazada");cJSON_Delete(j);goto end;}*outlen=used;ok=1;
end:if(!ok){if(!lastError[0])_snprintf(lastError,sizeof(lastError)-1,"%s/api/%s: fallo al %s (Windows %lu).",url,endpoint,stage,GetLastError());free(data);data=0;}if(request)InternetCloseHandle(request);if(connection)InternetCloseHandle(connection);if(session)InternetCloseHandle(session);return data;}
static cJSON* jsonurl(const char*url,const char*method,const char*endpoint,cJSON*body,const char*token){char*s=body?cJSON_PrintUnformatted(body):0;DWORD n;BYTE*b;cJSON*j;lastError[0]=0;b=http(url,method,endpoint,(BYTE*)s,s?strlen(s):0,token,0,&n);free(s);if(!b)return 0;j=cJSON_Parse((char*)b);free(b);if(!j)strcpy(lastError,"Respuesta JSON inv\303\241lida del servidor.");return j;}
static int selectroute(cJSON*c,char*url){
 cJSON*urls=cJSON_GetObjectItemCaseSensitive(c,"urls");int i,n=cJSON_GetArraySize(urls),attempts=0;const char*identity=str(c,"server_id");char line[1000];
 if(!*identity){strcpy(lastError,"El codigo no incluye identidad de servidor. Genera un codigo nuevo de PC.");return 0;}
 for(i=0;i<n&&i<12;i++){
  cJSON*v=cJSON_GetArrayItem(urls,i),*h;char host[250];WORD port;const char*value=cJSON_IsString(v)?v->valuestring:"";
  if(strlen(value)>250||strncmp(value,"http://",7)||!address(value,host,&port))continue;
  attempts++;if(routeVerbose){sprintf(line,"Probando %s/api/health ...",value);logmsg(line);}
  h=jsonurl(value,"GET","health",0,0);
  if(h){int valid=!strcmp(str(h,"service"),"PRINTER-TAB")&&!strcmp(str(h,"server_id"),identity);cJSON_Delete(h);
   if(!valid){_snprintf(lastError,sizeof(lastError)-1,"%s: identidad distinta. No se enviaron credenciales.",value);if(routeVerbose)logmsg(lastError);continue;}
   strcpy(url,value);if(routeVerbose||strcmp(activeRoute,value)){sprintf(line,"Servidor verificado: %s",value);logmsg(line);strcpy(activeRoute,value);}return 1;
  }
  if(routeVerbose)logmsg(lastError);
 }
 if(!attempts)strcpy(lastError,"No hay rutas HTTP utilizables en el codigo. Agrega una ruta LAN/VPN del mismo servidor en Ruta adicional y prueba la conexion.");
 return 0;
}
static int addroute(cJSON*c,const char*input){
 char value[260],host[250];WORD port;cJSON*old,*fresh;int i,n;const char*start=input;size_t len;
 while(*start&&isspace((unsigned char)*start))start++;len=strlen(start);while(len&&isspace((unsigned char)start[len-1]))len--;while(len&&start[len-1]=='/')len--;
 if(!len)return 1;if(len>250){strcpy(lastError,"Ruta adicional demasiado larga.");return 0;}memcpy(value,start,len);value[len]=0;
 if(!address(value,host,&port)){strcpy(lastError,"Ruta adicional invalida. Usa http://IP:puerto sin usuario, consultas o rutas.");return 0;}
 old=cJSON_GetObjectItemCaseSensitive(c,"urls");fresh=cJSON_CreateArray();cJSON_AddItemToArray(fresh,cJSON_CreateString(value));n=cJSON_GetArraySize(old);
 for(i=0;i<n&&cJSON_GetArraySize(fresh)<12;i++){cJSON*v=cJSON_GetArrayItem(old,i);if(cJSON_IsString(v)&&strcmp(v->valuestring,value))cJSON_AddItemToArray(fresh,cJSON_Duplicate(v,1));}
 cJSON_DeleteItemFromObjectCaseSensitive(c,"urls");cJSON_AddItemToObject(c,"urls",fresh);return 1;
}
static cJSON* envelope(void){
 char*decoded;cJSON*env,*version;
 if(strncmp(inputCode,"PT3.",4)||(decoded=unbase(inputCode+4))==0){strcpy(lastError,"Pega el codigo completo PT3 de PC.");return 0;}
 env=cJSON_Parse(decoded);free(decoded);version=cJSON_GetObjectItemCaseSensitive(env,"version");
 if(!env||strcmp(str(env,"service"),"PRINTER-TAB")||strcmp(str(env,"role"),"pc")||!cJSON_IsNumber(version)||version->valuedouble!=3||!*str(env,"server_id")||strlen(str(env,"code"))>100||!*str(env,"code")||!cJSON_IsArray(cJSON_GetObjectItem(env,"urls"))){strcpy(lastError,"Codigo invalido. Genera un codigo nuevo de PC en el servidor.");cJSON_Delete(env);return 0;}
 if(_stricmp(str(env,"email"),inputEmail)){strcpy(lastError,"El correo no coincide con el codigo.");cJSON_Delete(env);return 0;}
 if(!addroute(env,inputRoute)){cJSON_Delete(env);return 0;}return env;
}
static void probeconnection(void){
 cJSON*env=0,*target;char url[260];routeVerbose=1;
 if(!*inputCode&&config){env=cJSON_Duplicate(config,1);if(!addroute(env,inputRoute)){logmsg(lastError);goto done;}target=env;}
 else{env=envelope();if(!env){logmsg(lastError);goto done;}target=env;}
 if(selectroute(target,url))logmsg("Conexion correcta. Probar no consume el codigo. Usa Unir con codigo, o Guardar ruta si esta PC ya esta vinculada.");
 else{logmsg(lastError);logmsg("Si aparece 12002, abre esa misma ruta /api/health en el navegador del " PT_TARGET_A " y comprueba la ruta LAN/VPN al servidor.");}
 done:cJSON_Delete(env);routeVerbose=0;
}
static void saveroute(void){
 cJSON*next,*old;char url[260];const char*first;
 if(!config||!*inputRoute){logmsg("Primero vincula esta PC e indica una ruta adicional para guardar.");return;}
 next=cJSON_Duplicate(config,1);if(!addroute(next,inputRoute)){logmsg(lastError);cJSON_Delete(next);return;}
 routeVerbose=1;
 if(!selectroute(next,url)){routeVerbose=0;logmsg(lastError);cJSON_Delete(next);return;}routeVerbose=0;
 first=cJSON_GetArrayItem(cJSON_GetObjectItem(next,"urls"),0)->valuestring;
 if(strcmp(first,url)){logmsg("La ruta adicional no se verifico; se conserva la configuracion anterior.");cJSON_Delete(next);return;}
 if(!saveconfig(next)){logmsg("No se pudo guardar la ruta verificada.");cJSON_Delete(next);return;}
 old=config;config=next;cJSON_Delete(old);logmsg("Ruta verificada y guardada para la misma cuenta. No se cambio la vinculacion.");
}
static cJSON* api(const char*endpoint,cJSON*body){char url[260];if(!config||!selectroute(config,url))return 0;return jsonurl(url,body?"POST":"GET",endpoint,body,str(config,"token"));}
static cJSON* printers(void){DWORD needed=0,count=0,i;BOOL scanned;BYTE*b;cJSON*a=cJSON_CreateArray();scanned=EnumPrintersW(6,0,4,0,0,&needed,&count);if(!needed){if(scanned)return a;cJSON_Delete(a);return 0;}if(needed>16*1024*1024){cJSON_Delete(a);return 0;}b=(BYTE*)malloc(needed);if(!b){cJSON_Delete(a);return 0;}if(!EnumPrintersW(6,0,4,b,needed,&needed,&count)){free(b);cJSON_Delete(a);return 0;}if(count>2000){free(b);cJSON_Delete(a);return 0;}for(i=0;i<count;i++){PRINTER4*p=((PRINTER4*)b)+i;char*s=utf8(p->name);if(s){if(strncmp(s,"PRINTER-TAB - ",14)&&cJSON_GetArraySize(a)<200)cJSON_AddItemToArray(a,cJSON_CreateString(s));free(s);}}free(b);return a;}
static void enroll(void){cJSON*env,*body,*result,*old;char url[260];
 if(exists(L"recepcion.json")||exists(L"envio.json")){logmsg("Resuelve los trabajos pendientes antes de cambiar la vinculacion.");return;}
 env=envelope();if(!env){logmsg(lastError);return;}routeVerbose=1;
 if(!selectroute(env,url)){routeVerbose=0;logmsg(lastError);cJSON_Delete(env);return;}routeVerbose=0;
 body=cJSON_CreateObject();cJSON_AddStringToObject(body,"email",inputEmail);cJSON_AddStringToObject(body,"code",str(env,"code"));cJSON_AddStringToObject(body,"name",inputName);cJSON_AddStringToObject(body,"role","pc");result=jsonurl(url,"POST","enroll",body,0);cJSON_Delete(body);if(!result){logmsg(lastError);logmsg("Si se perdi\303\263 la respuesta, genera otro c\303\263digo; no se repite el registro autom\303\241ticamente.");cJSON_Delete(env);return;}if(!*str(result,"token")||strcmp(str(result,"server_id"),str(env,"server_id"))){logmsg("Respuesta de registro inv\303\241lida.");cJSON_Delete(result);cJSON_Delete(env);return;}cJSON_AddItemToObject(result,"urls",cJSON_Duplicate(cJSON_GetObjectItem(env,"urls"),1));if(!saveconfig(result)){logmsg("No se pudo guardar la vinculaci\303\263n cifrada. Genera un c\303\263digo nuevo y reintenta.");cJSON_Delete(result);}else{old=config;config=result;cJSON_Delete(old);PostMessage(win,WM_STATE,0,0);logmsg("PC vinculada. Inicia el agente y autoriza sus impresoras desde la consola del servidor.");}cJSON_Delete(env);}
#include "inventory_native.h"
static int inventory(const char*request){cJSON*b=cJSON_CreateObject(),*r;int ok;logmsg("Recopilando inventario del equipo. Espera hasta 180 segundos...");cJSON_AddItemToObject(b,"inventory",inv_collect());if(request&&*request)cJSON_AddStringToObject(b,"request",request);r=api("pc/inventory",b);ok=r!=0;if(ok)logmsg("Inventario enviado a la consola. Consulta Inventario / Excel.");else{logmsg(lastError);logmsg("Inventario no enviado. Se reintentara con el agente activo o usa Enviar inventario.");}cJSON_Delete(r);cJSON_Delete(b);return ok;}

static int reportpending(void){cJSON*p=loadjson(L"recepcion.json"),*r;if(!p)return !exists(L"recepcion.json");r=api("pc/finish",p);cJSON_Delete(p);if(!r)return 0;cJSON_Delete(r);erase(L"recepcion.json");erase(L"trabajo.pdf");return 1;}
static int idok(const char*s){int i;if(strlen(s)!=36)return 0;for(i=0;i<36;i++)if(i==8||i==13||i==18||i==23){if(s[i]!='-')return 0;}else if(!isxdigit((unsigned char)s[i]))return 0;return 1;}
static int quoted(WCHAR*out,int cap,int*at,const WCHAR*s){int slashes=0;const WCHAR*p=s;if(*at+3>=cap)return 0;out[(*at)++]='"';for(;;p++){if(*p=='\\'){slashes++;continue;}if(*p=='"'||!*p){int n=slashes*2+(*p=='"');while(n--){if(*at+2>=cap)return 0;out[(*at)++]='\\';}}else while(slashes--){if(*at+2>=cap)return 0;out[(*at)++]='\\';}slashes=0;if(!*p)break;if(*at+2>=cap)return 0;out[(*at)++]=*p;}out[(*at)++]='"';out[(*at)++]=' ';out[*at]=0;return 1;}
static void receivejob(cJSON*j){const char*id=str(j,"id"),*printer=str(j,"printer_name"),*mime=str(j,"mime");cJSON*receipt,*r,*names;const char*status="error",*message="Trabajo no procesado.";char endpoint[100],settings[100],*engine8;BYTE*data=0;DWORD n,exitcode;WCHAR file[MAX_PATH],engine[MAX_PATH],command[4096],*wprinter=0,*wsettings=0;STARTUPINFOW si;PROCESS_INFORMATION pi;int at=0,i,found=0,copies;char url[260];if(!idok(id)){logmsg("Identificador de trabajo inv\303\241lido.");return;}receipt=cJSON_CreateObject();cJSON_AddStringToObject(receipt,"id",id);cJSON_AddStringToObject(receipt,"status","unknown");cJSON_AddStringToObject(receipt,"message","El cliente se interrumpi\303\263. Revisar cola de Windows antes de reenviar.");if(!savejson(L"recepcion.json",receipt)){logmsg("No se pudo guardar el estado; no se imprimi\303\263.");cJSON_Delete(receipt);return;}
if(strcmp(mime,"application/pdf")){message="" PT_TARGET_A " admite PDF. Convierte la imagen a PDF antes de enviarla.";goto done;}names=printers();if(!names){message="No se pudo consultar la cola de impresi\303\263n local.";goto done;}for(i=0;i<cJSON_GetArraySize(names);i++)if(!strcmp(cJSON_GetArrayItem(names,i)->valuestring,printer))found=1;cJSON_Delete(names);if(!found){message="La impresora no est\303\241 instalada en esta PC.";goto done;}if(!selectroute(config,url)){message=lastError;goto done;}sprintf(endpoint,"pc/file/%s",id);lastError[0]=0;data=http(url,"GET",endpoint,0,0,str(config,"token"),0,&n);if(!data){message=lastError;goto done;}if(n<5||n>LIMIT||memcmp(data,"%PDF-",5)){message="Archivo PDF inv\303\241lido o mayor de 25 MB.";goto done;}path(file,L"trabajo.pdf");if(!writefile(file,data,n)){message="No se pudo guardar el PDF.";goto done;}lstrcpyW(engine,root);lstrcatW(engine,L"\\engine\\SumatraPDF.exe");if(GetFileAttributesW(engine)==INVALID_FILE_ATTRIBUTES){message="Falta el motor PDF para " PT_TARGET_A ".";goto done;}copies=cJSON_GetObjectItem(j,"copies")?cJSON_GetObjectItem(j,"copies")->valueint:1;if(copies<1||copies>20){message="Copias inv\303\241lidas.";goto done;}sprintf(settings,"%dx,%s,%s",copies,!strcmp(str(j,"scale"),"noscale")?"noscale":"fit",!strcmp(str(j,"color"),"monochrome")?"monochrome":"color");if(!strcmp(str(j,"paper"),"A4"))strcat(settings,",paper=A4");else if(!strcmp(str(j,"paper"),"letter"))strcat(settings,",paper=letter");wprinter=wide(printer);wsettings=wide(settings);if(!wprinter||!wsettings||lstrlenW(wprinter)>500){message="Nombre de impresora inv\303\241lido.";goto done;}command[0]=0;if(!quoted(command,4096,&at,engine)||!quoted(command,4096,&at,L"-print-to")||!quoted(command,4096,&at,wprinter)||!quoted(command,4096,&at,L"-print-settings")||!quoted(command,4096,&at,wsettings)||!quoted(command,4096,&at,L"-silent")||!quoted(command,4096,&at,file)){message="Comando demasiado largo.";goto done;}memset(&si,0,sizeof si);memset(&pi,0,sizeof pi);si.cb=sizeof si;if(!CreateProcessW(engine,command,0,0,FALSE,CREATE_NO_WINDOW,0,root,&si,&pi)){message="No se pudo iniciar el motor PDF de " PT_TARGET_A ".";goto done;}CloseHandle(pi.hThread);status="unknown";if(WaitForSingleObject(pi.hProcess,180000)==WAIT_OBJECT_0&&GetExitCodeProcess(pi.hProcess,&exitcode)&&exitcode==0){status="submitted";message="Enviado al controlador; no confirma salida f\303\255sica de papel.";}else message="Resultado incierto. Revisa la cola de Windows antes de reenviar.";CloseHandle(pi.hProcess);
done:free(data);free(wprinter);free(wsettings);set(receipt,"status",status);set(receipt,"message",message);if(!savejson(L"recepcion.json",receipt))logmsg("No se pudo actualizar el resultado; se conserva como incierto.");logmsg(message);cJSON_Delete(receipt);reportpending();}
static int heartbeat(void){cJSON*b=cJSON_CreateObject(),*names=printers(),*r;cJSON_AddStringToObject(b,"app_version","0.8.3");cJSON_AddStringToObject(b,"architecture","x86");cJSON_AddStringToObject(b,"os_name","Windows " PT_TARGET_A);cJSON_AddBoolToObject(b,"update_capable",0);if(names)cJSON_AddItemToObject(b,"printers",names);else cJSON_AddStringToObject(b,"printer_warning","" PT_TARGET_A " no pudo consultar las impresoras; se conserva la lista anterior.");r=api("pc/heartbeat",b);cJSON_Delete(b);if(!r){logmsg(lastError);return 0;}{int sent=0;if(*str(r,"inventory_request"))sent=inventory(str(r,"inventory_request"));cJSON_Delete(r);return sent;}}
static void remotes(void){cJSON*r=api("client/printers",0);char*s;if(!r){logmsg(lastError);return;}s=cJSON_PrintUnformatted(r);cJSON_Delete(r);if(!PostMessage(win,WM_PRINTERS,0,(LPARAM)s))free(s);}
static int uuid(char*out){GUID g;WCHAR w[40];char*s;int i;if(CoCreateGuid(&g)!=S_OK)return 0;if(!StringFromGUID2(&g,w,40))return 0;s=utf8(w);if(!s)return 0;memcpy(out,s+1,36);out[36]=0;for(i=0;i<36;i++)out[i]=(char)tolower(out[i]);free(s);return idok(out);}
static void sendpdf(void){cJSON*p=loadjson(L"envio.json"),*opts,*r=0;WCHAR pdf[MAX_PATH];DWORD n;BYTE*data=0;char id[40],endpoint[100],url[260],*options=0,*encoded=0,headers[4000];if(!p){if(exists(L"envio.json")){logmsg("Estado pendiente da\303\261ado. No se cre\303\263 otro env\303\255o.");return;}if(!*selectedId||lstrlenW(chosen)==0){logmsg("Elige impresora autorizada y PDF, o reintenta el env\303\255o pendiente.");return;}data=readfile(chosen,&n,LIMIT);if(!data||n<5||memcmp(data,"%PDF-",5)){free(data);logmsg("Selecciona un PDF de hasta 25 MB.");return;}path(pdf,L"envio.pdf");if(!uuid(id)||!writefile(pdf,data,n)){free(data);logmsg("No se pudo preparar el env\303\255o.");return;}free(data);data=0;p=cJSON_CreateObject();cJSON_AddStringToObject(p,"id",id);cJSON_AddStringToObject(p,"device",str(config,"id"));cJSON_AddStringToObject(p,"server_id",str(config,"server_id"));opts=cJSON_CreateObject();cJSON_AddStringToObject(opts,"printer",selectedId);cJSON_AddStringToObject(opts,"name","Documento desde PRINTER-TAB " PT_TARGET_A "");cJSON_AddNumberToObject(opts,"copies",1);cJSON_AddStringToObject(opts,"scale","fit");cJSON_AddStringToObject(opts,"paper","driver");cJSON_AddStringToObject(opts,"color","color");cJSON_AddItemToObject(p,"options",opts);if(!savejson(L"envio.json",p)){cJSON_Delete(p);logmsg("No se pudo guardar el identificador; no se envi\303\263.");return;}}
if(strcmp(str(p,"device"),str(config,"id"))||strcmp(str(p,"server_id"),str(config,"server_id"))||!idok(str(p,"id"))){logmsg("El pendiente pertenece a otra vinculaci\303\263n; no se envi\303\263.");goto end;}path(pdf,L"envio.pdf");data=readfile(pdf,&n,LIMIT);if(!data||!selectroute(config,url)){logmsg(data?lastError:"Falta el PDF pendiente.");goto end;}opts=cJSON_GetObjectItem(p,"options");options=cJSON_PrintUnformatted(opts);if(!options)goto end;encoded=b64((BYTE*)options,strlen(options));if(!encoded||strlen(encoded)>3000)goto end;sprintf(headers,"Content-Type: application/pdf\r\nX-Print-Options: %s\r\n",encoded);sprintf(endpoint,"client/jobs/%s",str(p,"id"));{DWORD size;BYTE*answer;lastError[0]=0;answer=http(url,"POST",endpoint,data,n,str(config,"token"),headers,&size);if(!answer){logmsg(lastError);logmsg("Se conserva el mismo identificador. Usa Enviar / reintentar PDF; no generes otra copia.");goto end;}r=cJSON_Parse((char*)answer);free(answer);}if(r&&!strcmp(str(r,"id"),str(p,"id"))){logmsg("Trabajo registrado en el servidor. Revisa su estado desde la consola; no confirma salida f\303\255sica.");erase(L"envio.json");erase(L"envio.pdf");}else logmsg("Respuesta no reconocida; se conserva el env\303\255o pendiente.");
end:free(data);free(options);free(encoded);cJSON_Delete(r);cJSON_Delete(p);}
static DWORD WINAPI worker(LPVOID unused){
    DWORD beat=0,auditRetry=0;int autoAudit=1;
    while(!quit){LONG op=InterlockedCompareExchange(&task,0,0);
        if(op>0){
            if(op==1)enroll();else if(op==5)probeconnection();
            else if(!config)logmsg("Primero une esta PC con el codigo.");
            else if(op==2){running=1;beat=0;autoAudit=1;auditRetry=0;logmsg("Agente iniciado. Manten esta ventana abierta para recibir trabajos.");}
            else if(op==3)remotes();else if(op==4)sendpdf();else if(op==6)saveroute();
            else if(op==7){autoAudit=!inventory(0);auditRetry=GetTickCount();}
            InterlockedExchange(&task,0);
        }
        /* Audit heartbeat is independent of enabling physical printing. */
        if(config&&!quit){
            if(GetTickCount()-beat>15000||!beat){if(heartbeat())autoAudit=0;beat=GetTickCount();}
            if(autoAudit&&(!auditRetry||GetTickCount()-auditRetry>60000)){autoAudit=!inventory(0);auditRetry=GetTickCount();}
            if(running&&!quit){cJSON*b,*r,*j;
                if(!reportpending()){logmsg("Resultado pendiente de confirmar; no se reclaman otros trabajos.");WaitForSingleObject(wakeEvent,5000);continue;}
                b=cJSON_CreateObject();r=api("pc/claim",b);cJSON_Delete(b);
                if(r){j=cJSON_GetObjectItem(r,"job");if(cJSON_IsObject(j))receivejob(j);cJSON_Delete(r);}else logmsg(lastError);
            }
        }
        WaitForSingleObject(wakeEvent,config?3000:1000);
    }return 0;
}

static HWND control(const char*cls,const char*label,DWORD style,int x,int y,int w,int h,int id){WCHAR*a=wide(cls),*b=wide(label);HWND c=CreateWindowExW(0,a,b,WS_CHILD|WS_VISIBLE|style,x,y,w,h,win,(HMENU)id,GetModuleHandle(0),0);free(a);free(b);SendMessage(c,WM_SETFONT,(WPARAM)GetStockObject(DEFAULT_GUI_FONT),TRUE);return c;}
static void readcontrol(HWND control,char*out,int cap){WCHAR*b=(WCHAR*)calloc(cap,2);char*s;GetWindowTextW(control,b,cap);s=utf8(b);if(s){strncpy(out,s,cap-1);out[cap-1]=0;free(s);}free(b);}
static int begintask(void){if(InterlockedCompareExchange(&task,-1,0)!=0){logmsg("Espera a que termine la operaci\303\263n actual.");return 0;}return 1;}
static LRESULT CALLBACK proc(HWND h,UINT m,WPARAM w,LPARAM l){if(m==WM_LOG){char*s=(char*)l;WCHAR*v=wide(s);int n=GetWindowTextLengthW(logbox);if(n>45000){SetWindowTextW(logbox,L"");n=0;}SendMessage(logbox,EM_SETSEL,n,n);SendMessageW(logbox,EM_REPLACESEL,0,(LPARAM)v);SendMessageW(logbox,EM_REPLACESEL,0,(LPARAM)L"\r\n");free(v);free(s);return 0;}if(m==WM_STATE){SetWindowTextW(statusbox,L"PC vinculada. Inicia el agente y asigna permisos desde la consola del servidor.");SetWindowTextW(codebox,L"");return 0;}if(m==WM_PRINTERS){char*s=(char*)l;cJSON*j=cJSON_Parse(s),*a=cJSON_GetObjectItem(j,"printers");int i;remoteCount=0;SendMessage(remoteBox,CB_RESETCONTENT,0,0);for(i=0;i<cJSON_GetArraySize(a)&&remoteCount<200;i++){cJSON*p=cJSON_GetArrayItem(a,i);char label[900];WCHAR*v;const char*id=str(p,"id");if(strlen(id)!=32||strspn(id,"0123456789abcdef")!=32)continue;strcpy(remoteIds[remoteCount++],id);_snprintf(label,sizeof(label)-1,"%.350s - %.350s",str(p,"pc"),str(p,"name"));v=wide(label);SendMessageW(remoteBox,CB_ADDSTRING,0,(LPARAM)v);free(v);}if(remoteCount)SendMessage(remoteBox,CB_SETCURSEL,0,0);logmsg(remoteCount?"Impresoras autorizadas actualizadas.":"No hay impresoras asignadas a esta PC en la consola.");cJSON_Delete(j);free(s);return 0;}
if(m==WM_COMMAND){int id=LOWORD(w);if(id==101||id==108||id==109){if(id==101&&MessageBoxW(h,L"\277Unir esta PC con el c\363digo indicado? Si ya estaba vinculada, genera un c\363digo nuevo de PC.",L"PRINTER-TAB " PT_TARGET_W L"",MB_OKCANCEL|MB_ICONQUESTION)!=IDOK)return 0;if(begintask()){if(id==101)running=0;readcontrol(emailbox,inputEmail,sizeof inputEmail);readcontrol(codebox,inputCode,sizeof inputCode);readcontrol(namebox,inputName,sizeof inputName);readcontrol(routebox,inputRoute,sizeof inputRoute);if(!*inputEmail||!*inputName){InterlockedExchange(&task,0);logmsg("Escribe correo y nombre del equipo.");}else{InterlockedExchange(&task,id==108?5:id==109?6:1);SetEvent(wakeEvent);}}}else if(id==102||id==104||id==106||id==110){if(begintask()){if(id==106){int index=(int)SendMessage(remoteBox,CB_GETCURSEL,0,0);selectedId[0]=0;if(index>=0&&index<remoteCount)strcpy(selectedId,remoteIds[index]);}InterlockedExchange(&task,id==102?2:id==104?3:id==110?7:4);SetEvent(wakeEvent);}}else if(id==103){running=0;logmsg("Agente detenido para nuevos reclamos. Un trabajo ya entregado al controlador puede continuar.");}else if(id==105){OPENFILE of;memset(&of,0,sizeof of);of.size=sizeof of;of.owner=h;of.filter=L"PDF (*.pdf)\0*.pdf\0\0";of.file=chosen;of.maxFile=MAX_PATH;of.flags=0x1000|0x80000;of.defExt=L"pdf";if(task==0&&GetOpenFileNameW(&of))SetWindowTextW(filebox,chosen);}else if(id==107&&task==0){if(MessageBoxW(h,L"\277Descartar el env\355o local pendiente? Esto NO cancela un trabajo ya registrado en el servidor. Revisa la consola y su cola antes de enviar otra copia.",L"PRINTER-TAB " PT_TARGET_W L"",MB_OKCANCEL|MB_ICONWARNING)==IDOK){if(begintask()){erase(L"envio.json");erase(L"envio.pdf");InterlockedExchange(&task,0);logmsg("Pendiente local descartado por el usuario.");}}}return 0;}if(m==WM_CLOSE){if(MessageBoxW(h,L"\277Salir de PRINTER-TAB " PT_TARGET_W L"? Dejar\341 de recibir trabajos. Los enviados al controlador pueden continuar.",L"PRINTER-TAB " PT_TARGET_W L"",MB_OKCANCEL|MB_ICONQUESTION)==IDOK){running=0;quit=1;SetEvent(wakeEvent);DestroyWindow(h);}return 0;}if(m==WM_DESTROY){PostQuitMessage(0);return 0;}return DefWindowProcW(h,m,w,l);}
int WINAPI WinMain(HINSTANCE instance,HINSTANCE prev,LPSTR command,int show){WNDCLASSW wc;MSG msg;HANDLE mutex,thread;WCHAR machine[100],ico[MAX_PATH];DWORD chars=100;char*name;HICON icon;mutex=CreateMutexW(0,FALSE,PT_MUTEX_W);if(GetLastError()==ERROR_ALREADY_EXISTS){MessageBoxW(0,L"PRINTER-TAB " PT_TARGET_W L" ya est\341 abierto. Revisa sus ventanas.",L"PRINTER-TAB " PT_TARGET_W L"",MB_OK);return 0;}if(SHGetFolderPathW(0,28,0,0,home)!=S_OK)return 1;if(lstrlenW(home)>MAX_PATH-70)return 1;lstrcatW(home,L"\\" PT_PROFILE_W);CreateDirectoryW(home,0);if(!GetModuleFileNameW(0,root,MAX_PATH)||lstrlenW(root)>=MAX_PATH-1)return 1;{WCHAR*p=wcsrchr(root,L'\\');if(!p)return 1;*p=0;}lstrcpyW(ico,root);lstrcatW(ico,L"\\app.ico");icon=(HICON)LoadImageW(0,ico,IMAGE_ICON,32,32,LR_LOADFROMFILE);config=loadconfig();memset(&wc,0,sizeof wc);wc.lpfnWndProc=proc;wc.hInstance=instance;wc.hCursor=LoadCursor(0,IDC_ARROW);wc.hbrBackground=(HBRUSH)(COLOR_BTNFACE+1);wc.lpszClassName=L"PrinterTabXP";wc.hIcon=icon;RegisterClassW(&wc);win=CreateWindowW(wc.lpszClassName,L"PRINTER-TAB " PT_TARGET_W L" \267 Cliente de impresi\363n",WS_OVERLAPPED|WS_CAPTION|WS_SYSMENU|WS_MINIMIZEBOX,60,40,820,710,0,0,instance,0);control("STATIC","PRINTER-TAB " PT_TARGET_A "",0,20,16,600,25,0);statusbox=control("STATIC",config?"Vinculaci\303\263n guardada. Inicia el agente cuando tengas conexi\303\263n.":"Une esta PC al servidor con correo y c\303\263digo completo de PC.",0,20,45,760,30,0);control("STATIC","Correo de la cuenta",0,20,83,220,18,0);emailbox=control("EDIT",config?str(config,"email"):"",WS_BORDER|ES_AUTOHSCROLL,20,104,360,25,0);control("STATIC","Nombre de esta PC",0,400,83,350,18,0);GetComputerNameW(machine,&chars);name=utf8(machine);namebox=control("EDIT",name?name:"PC-" PT_TARGET_A "",WS_BORDER|ES_AUTOHSCROLL,400,104,370,25,0);free(name);SendMessage(namebox,EM_SETLIMITTEXT,80,0);SendMessage(emailbox,EM_SETLIMITTEXT,200,0);control("STATIC","C\303\263digo de registro completo (PT3...) generado por el servidor",0,20,143,730,18,0);codebox=control("EDIT","",WS_BORDER|ES_MULTILINE|ES_AUTOVSCROLL|WS_VSCROLL,20,165,500,65,0);SendMessage(codebox,EM_SETLIMITTEXT,8192,0);control("STATIC","Ruta adicional LAN/VPN (opcional)",0,535,143,235,18,0);routebox=control("EDIT","",WS_BORDER|ES_AUTOHSCROLL,535,165,235,25,0);SendMessage(routebox,EM_SETLIMITTEXT,250,0);control("BUTTON","Guardar ruta verificada",0,535,199,235,26,109);control("BUTTON","Unir con c\303\263digo",0,20,242,165,32,101);control("BUTTON","Probar conexi\303\263n",0,195,242,170,32,108);control("BUTTON","Iniciar / publicar impresoras",0,375,242,240,32,102);control("BUTTON","Detener agente",0,625,242,145,32,103);control("STATIC","Imprimir un PDF en una impresora autorizada de otra PC",0,20,291,730,20,0);remoteBox=control("COMBOBOX","",CBS_DROPDOWNLIST|WS_VSCROLL,20,316,535,200,0);control("BUTTON","Actualizar impresoras",0,565,314,205,30,104);filebox=control("EDIT","",WS_BORDER|ES_READONLY|ES_AUTOHSCROLL,20,354,535,26,0);control("BUTTON","Elegir PDF",0,565,351,205,32,105);control("BUTTON","Enviar / reintentar PDF",0,20,389,245,32,106);control("BUTTON","Descartar env\303\255o pendiente",0,275,389,245,32,107);control("BUTTON","Enviar inventario",0,530,389,240,32,110);logbox=control("EDIT","",WS_BORDER|ES_MULTILINE|ES_AUTOVSCROLL|ES_READONLY|WS_VSCROLL,20,437,750,165,0);control("STATIC","Aplicaciones gestionadas, desarrolladas y administradas por \303\201rea de TI GMP",0,20,616,750,20,0);control("STATIC","sistemas@grupomipan.com \302\267 Cliente " PT_TARGET_A ": PDF por LAN/VPN; servidor moderno",0,20,638,750,20,0);wakeEvent=CreateEvent(0,FALSE,FALSE,0);thread=CreateThread(0,0,worker,0,0,0);if(!thread)return 1;CloseHandle(thread);ShowWindow(win,show);UpdateWindow(win);while(GetMessageW(&msg,0,0,0)>0){TranslateMessage(&msg);DispatchMessageW(&msg);}CloseHandle(mutex);return 0;}
