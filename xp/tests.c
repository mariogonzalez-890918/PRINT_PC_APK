#define PT_INVENTORY_FIXTURE
#define WinMain xp_test_unused_winmain
#include "client.c"
#undef WinMain
#define CHECK(x) if(!(x)){fprintf(stderr,"FAIL line %d: %s\n",__LINE__,#x);return 1;}
#include "inventory_fixtures.h"
int main(int argc,char**argv){char host[250],url[260],*enc,*dec;WORD port;int at=0;WCHAR cmd[1000],*w;cJSON*b,*r,*pending,*roundtrip;DWORD n;BYTE*raw;WCHAR file[MAX_PATH];if(argc!=9)return 2;CHECK(inventory_fixture_tests()==0);
CHECK(address("http://127.0.0.1:8765",host,&port)&&port==8765);CHECK(!address("https://host",host,&port));CHECK(!address("http://u:p@host",host,&port));CHECK(!address("http://host:99999999",host,&port));CHECK(!address("http://host/path",host,&port));
enc=b64((BYTE*)"ABCxyz",6);dec=unbase(enc);CHECK(!strcmp(dec,"ABCxyz"));free(enc);free(dec);CHECK(!unbase("**"));
CHECK(quoted(cmd,1000,&at,L"printer \" quoted\\"));CHECK(wcsstr(cmd,L"\\\"")!=0);
w=wide(argv[5]);lstrcpyW(home,w);free(w);CreateDirectoryW(home,0);config=cJSON_CreateObject();cJSON_AddStringToObject(config,"token",argv[3]);cJSON_AddStringToObject(config,"id",argv[4]);cJSON_AddStringToObject(config,"server_id",argv[2]);b=cJSON_CreateArray();cJSON_AddItemToArray(b,cJSON_CreateString(argv[1]));cJSON_AddItemToObject(config,"urls",b);
w=wide("\303\263");CHECK(w&&w[0]==0x00f3);free(w);CHECK(L"\363"[0]==0x00f3);
strcpy(inputEmail,"xp@example.test");strcpy(inputName,"XP fixture");strncpy(inputCode,argv[8],sizeof inputCode-1);
sprintf(inputRoute,"  %s/  ",argv[1]);r=envelope();CHECK(r);CHECK(!strcmp(cJSON_GetArrayItem(cJSON_GetObjectItem(r,"urls"),0)->valuestring,argv[1]));cJSON_Delete(r);probeconnection();
strcpy(inputRoute,"https://invalid.example");r=envelope();CHECK(!r);inputRoute[0]=0;
sprintf(inputRoute,"%s/",argv[1]);saveroute();CHECK(!strcmp(cJSON_GetArrayItem(cJSON_GetObjectItem(config,"urls"),0)->valuestring,argv[1]));
strcpy(inputRoute,"http://127.0.0.1:1");saveroute();CHECK(!strcmp(cJSON_GetArrayItem(cJSON_GetObjectItem(config,"urls"),0)->valuestring,argv[1]));inputRoute[0]=0;
CHECK(!jsonurl("http://127.0.0.1:1","GET","health",0,0));CHECK(strstr(lastError,"127.0.0.1:1/api/health")!=0);
CHECK(selectroute(config,url));set(config,"server_id","wrong-server");CHECK(!selectroute(config,url));set(config,"server_id",argv[2]);CHECK(saveconfig(config));roundtrip=loadconfig();CHECK(roundtrip&&!strcmp(str(roundtrip,"token"),argv[3]));cJSON_Delete(roundtrip);path(file,L"cuenta.dat");raw=readfile(file,&n,100000);CHECK(raw&&strstr((char*)raw,argv[3])==0);free(raw);
b=cJSON_CreateObject();r=cJSON_CreateArray();cJSON_AddItemToArray(r,cJSON_CreateString("XP fixture printer"));cJSON_AddItemToObject(b,"printers",r);r=api("pc/heartbeat",b);CHECK(r!=0);CHECK(*str(r,"inventory_request"));set(config,"token","invalid-fixture-token");CHECK(!inventory(str(r,"inventory_request")));set(config,"token",argv[3]);CHECK(inventory(str(r,"inventory_request")));cJSON_Delete(r);cJSON_Delete(b);
r=api("client/printers",0);CHECK(cJSON_GetArraySize(cJSON_GetObjectItem(r,"printers"))==1);cJSON_Delete(r);
CHECK(idok("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"));CHECK(!idok("../../etc"));strcpy(selectedId,argv[6]);w=wide(argv[7]);lstrcpyW(chosen,w);free(w);sendpdf();CHECK(!exists(L"envio.json"));CHECK(!exists(L"envio.pdf"));
CHECK(uuid(host));pending=cJSON_CreateObject();cJSON_AddStringToObject(pending,"id",host);cJSON_AddStringToObject(pending,"status","unknown");cJSON_AddStringToObject(pending,"message","synthetic interrupted job");CHECK(savejson(L"recepcion.json",pending));roundtrip=loadjson(L"recepcion.json");CHECK(roundtrip&&!strcmp(str(roundtrip,"status"),"unknown"));cJSON_Delete(roundtrip);cJSON_Delete(pending);erase(L"recepcion.json");
cJSON_Delete(config);puts("Native " PT_TARGET_A " protocol, DPAPI, UUID, PDF upload and durable marker: OK");return 0;}
