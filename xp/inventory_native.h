/* Read-only legacy Windows inventory. ASCII source; UTF-8 is escaped where needed.
   Fixed WMIC queries only: no Win32_Product, remote commands or PowerShell. */
IMPORT LONG WINAPI RegOpenKeyExW(HKEY,LPCWSTR,DWORD,DWORD,PHKEY);
IMPORT LONG WINAPI RegQueryValueExW(HKEY,LPCWSTR,LPDWORD,LPDWORD,LPBYTE,LPDWORD);
IMPORT LONG WINAPI RegEnumKeyExW(HKEY,DWORD,LPWSTR,LPDWORD,LPDWORD,LPWSTR,LPDWORD,PFILETIME);
IMPORT LONG WINAPI RegCloseKey(HKEY);

#define INV_UNKNOWN "No disponible"
static void inv_error(cJSON *errors,const char *source,const char *reason){
    char text[300];_snprintf(text,sizeof text-1,"%s: %s",source,reason);text[sizeof text-1]=0;
    cJSON_AddItemToArray(errors,cJSON_CreateString(text));
}
static char *inv_trim(char *s){char *end;while(*s==' '||*s=='\t'||*s=='\r')s++;end=s+strlen(s);while(end>s&&(end[-1]==' '||end[-1]=='\t'||end[-1]=='\r'))*--end=0;return s;}
/* WMIC /value has one blank line between records; CR CR LF is common. */
static cJSON *inv_parse(char *text){
    cJSON *rows=cJSON_CreateArray(),*row=cJSON_CreateObject();char *p=text,*next,*line,*eq;
    while(p&&*p){next=strchr(p,'\n');if(next)*next++=0;line=inv_trim(p);
        if(!*line){if(row->child){cJSON_AddItemToArray(rows,row);row=cJSON_CreateObject();}}
        else if((eq=strchr(line,'='))!=0){*eq++=0;line=inv_trim(line);eq=inv_trim(eq);
            if(*line){if(cJSON_HasObjectItem(row,line)){cJSON_AddItemToArray(rows,row);row=cJSON_CreateObject();}cJSON_AddStringToObject(row,line,eq);}}
        p=next;
    }
    if(row->child)cJSON_AddItemToArray(rows,row);else cJSON_Delete(row);return rows;
}
static char *inv_decode(BYTE *raw,DWORD n){
    WCHAR *w;char *result;int count;
    if(n>=2&&((raw[0]==255&&raw[1]==254)||(raw[0]&&raw[1]==0))){
        DWORD skip=raw[0]==255?2:0;w=(WCHAR*)calloc((n-skip)/2+1,2);if(!w)return 0;
        memcpy(w,raw+skip,(n-skip)&~1);result=utf8(w);free(w);return result;
    }
    count=MultiByteToWideChar(1 /* CP_OEMCP */,0,(char*)raw,n,0,0);if(count<=0)return 0;
    w=(WCHAR*)calloc(count+1,2);if(!w)return 0;MultiByteToWideChar(1 /* CP_OEMCP */,0,(char*)raw,n,w,count);result=utf8(w);free(w);return result;
}
#ifndef PT_INVENTORY_FIXTURE
static char *inv_wmic(const WCHAR *arguments){
    WCHAR system[MAX_PATH],exe[MAX_PATH],output[MAX_PATH],command[1300];
    SECURITY_ATTRIBUTES sa;STARTUPINFOW si;PROCESS_INFORMATION pi;HANDLE file;
    DWORD n,code=1,wait;BYTE *raw;char *text=0;
    if(!GetSystemDirectoryW(system,MAX_PATH)||lstrlenW(system)>MAX_PATH-30)return 0;
    lstrcpyW(exe,system);lstrcatW(exe,L"\\wbem\\wmic.exe");
    path(output,L"inventario-wmi.tmp");memset(&sa,0,sizeof sa);sa.nLength=sizeof sa;sa.bInheritHandle=TRUE;
    file=CreateFileW(output,GENERIC_READ|GENERIC_WRITE,0,&sa,CREATE_ALWAYS,FILE_ATTRIBUTE_TEMPORARY,0);
    if(file==INVALID_HANDLE_VALUE)return 0;
    /* Only constant arguments from inv_collect are accepted by this internal function. */
    lstrcpyW(command,L"\"");lstrcatW(command,exe);lstrcatW(command,L"\" /interactive:off ");
    if(lstrlenW(command)+lstrlenW(arguments)>=1299){CloseHandle(file);DeleteFileW(output);return 0;}
    lstrcatW(command,arguments);memset(&si,0,sizeof si);memset(&pi,0,sizeof pi);si.cb=sizeof si;
    si.dwFlags=STARTF_USESTDHANDLES|STARTF_USESHOWWINDOW;si.wShowWindow=SW_HIDE;
    si.hStdOutput=file;si.hStdError=file;si.hStdInput=file;
    if(CreateProcessW(exe,command,0,0,TRUE,CREATE_NO_WINDOW,0,system,&si,&pi)){
        CloseHandle(pi.hThread);wait=WaitForSingleObject(pi.hProcess,8000);
        if(wait==WAIT_OBJECT_0)GetExitCodeProcess(pi.hProcess,&code);
        else {TerminateProcess(pi.hProcess,1);WaitForSingleObject(pi.hProcess,1000);}
        CloseHandle(pi.hProcess);
    }
    CloseHandle(file);
    if(code==0){raw=readfile(output,&n,256*1024);if(raw){text=inv_decode(raw,n);free(raw);}}
    DeleteFileW(output);return text;
}
#else
static char *inv_wmic(const WCHAR *arguments);
#endif
static cJSON *inv_query(const WCHAR *args,const char *name,cJSON *errors,int *ok){
    char *text=inv_wmic(args);cJSON *rows;
    *ok=text!=0;if(!text){inv_error(errors,name,"consulta no disponible, sin permiso o tiempo agotado");return cJSON_CreateArray();}
    rows=inv_parse(text);free(text);return rows;
}
static cJSON *inv_first(cJSON *rows){return cJSON_GetArrayItem(rows,0);}
static double inv_number(cJSON *row,const char *key){return atof(str(row,key));}
static void inv_copy(cJSON *dest,const char *key,cJSON *source,const char *field){const char *v=str(source,field);if(*v)set(dest,key,v);}
static void inv_join(cJSON *dest,const char *key,const char *value){
    const char *old=str(dest,key);char *s;if(!value||!*value)return;
    if(!*old||!strcmp(old,INV_UNKNOWN)){set(dest,key,value);return;}
    if(!strcmp(old,value))return;if(strlen(old)+strlen(value)>4000)return;
    s=(char*)malloc(strlen(old)+strlen(value)+4);if(!s)return;sprintf(s,"%s; %s",old,value);set(dest,key,s);free(s);
}
static void inv_component(cJSON *components,const char *category,cJSON *values){
    cJSON *item;if(cJSON_GetArraySize(components)>=450)return;
    item=cJSON_CreateObject();cJSON_AddStringToObject(item,"category",category);cJSON_AddItemToObject(item,"data",cJSON_Duplicate(values,1));cJSON_AddItemToArray(components,item);
}
static int inv_identifier(const char *s){
    char canonical[200];int i,n=0,nonzero=0;for(i=0;s[i]&&n<199;i++)if(isalnum((unsigned char)s[i])){canonical[n++]=(char)tolower((unsigned char)s[i]);if(s[i]!='0')nonzero=1;}canonical[n]=0;
    return n&&nonzero&&strcmp(canonical,"none")&&strcmp(canonical,"unknown")&&strcmp(canonical,"defaultstring")&&strcmp(canonical,"systemserialnumber")&&strcmp(canonical,"tobefilledbyoem")&&strcmp(canonical,"notapplicable")&&strcmp(canonical,"notspecified");
}
static int inv_contains(const char *text,const char *needle){
    size_t i,j,n=strlen(needle);for(i=0;text[i];i++){for(j=0;j<n&&text[i+j]&&tolower((unsigned char)text[i+j])==tolower((unsigned char)needle[j]);j++);if(j==n)return 1;}return 0;
}
static const char *inv_ram(int type){switch(type){case 17:return "SDRAM";case 18:return "SGRAM";case 19:return "RDRAM";case 20:return "DDR";case 21:return "DDR2";case 22:return "DDR2 FB-DIMM";case 24:return "DDR3";case 25:return "FBD2";case 26:return "DDR4";default:return INV_UNKNOWN;}}
static int inv_reg_string(HKEY key,const WCHAR *name,char *out,int cap){
    WCHAR value[2048];DWORD bytes=sizeof(value)-2,type=0;char *s;LONG e;
    out[0]=0;e=RegQueryValueExW(key,name,0,&type,(BYTE*)value,&bytes);
    if(e!=ERROR_SUCCESS||(type!=REG_SZ&&type!=REG_EXPAND_SZ))return 0;
    value[bytes/2]=0;s=utf8(value);if(!s)return 0;strncpy(out,s,cap-1);out[cap-1]=0;free(s);return 1;
}
static void inv_office_item(cJSON *summary,cJSON *components,const char *name,const char *version,const char *source){
    cJSON *item;int i;for(i=0;i<cJSON_GetArraySize(components);i++){cJSON *existing=cJSON_GetObjectItem(cJSON_GetArrayItem(components,i),"data");if(!strcmp(str(existing,"Nombre"),name)&&!strcmp(str(existing,"Version"),*version?version:INV_UNKNOWN))return;}item=cJSON_CreateObject();inv_join(summary,"office_type",name);inv_join(summary,"office_version",version);
    set(summary,"office_presence","Detectado");cJSON_AddStringToObject(item,"Nombre",name);cJSON_AddStringToObject(item,"Version",*version?version:INV_UNKNOWN);cJSON_AddStringToObject(item,"Fuente",source);inv_component(components,"Office",item);cJSON_Delete(item);
}
#ifndef PT_INVENTORY_FIXTURE
static void inv_office(cJSON *summary,cJSON *components,cJSON *errors){
    HKEY key,child;WCHAR sub[260];DWORD count,i;int view,rootIndex,accessErrors=0;LONG e;
    char name[3000],version[500];const DWORD views[]={0,0x0100,0x0200};
    for(view=0;view<3;view++){
        e=RegOpenKeyExW(HKEY_LOCAL_MACHINE,L"SOFTWARE\\Microsoft\\Office\\ClickToRun\\Configuration",0,KEY_READ|views[view],&key);
        if(e==ERROR_SUCCESS){
            inv_reg_string(key,L"ProductReleaseIds",name,sizeof name);inv_reg_string(key,L"VersionToReport",version,sizeof version);
            if(*name)inv_office_item(summary,components,name,version,"Registro Click-to-Run (configuracion)");RegCloseKey(key);
        }else if(e==ERROR_ACCESS_DENIED)accessErrors++;
        for(rootIndex=0;rootIndex<2;rootIndex++){
            e=RegOpenKeyExW(rootIndex?HKEY_CURRENT_USER:HKEY_LOCAL_MACHINE,L"SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Uninstall",0,KEY_READ|views[view],&key);
            if(e!=ERROR_SUCCESS){if(e==ERROR_ACCESS_DENIED)accessErrors++;continue;}
            for(i=0;i<2000;i++){
                count=260;e=RegEnumKeyExW(key,i,sub,&count,0,0,0,0);if(e==ERROR_NO_MORE_ITEMS)break;if(e!=ERROR_SUCCESS){accessErrors++;break;}
                if(RegOpenKeyExW(key,sub,0,KEY_READ|views[view],&child)!=ERROR_SUCCESS){accessErrors++;continue;}
                inv_reg_string(child,L"DisplayName",name,sizeof name);inv_reg_string(child,L"DisplayVersion",version,sizeof version);RegCloseKey(child);
                if(!strncmp(name,"Microsoft ",10)&&(inv_contains(name,"office")||inv_contains(name,"365")||inv_contains(name,"word")||inv_contains(name,"excel")||inv_contains(name,"outlook")||inv_contains(name,"powerpoint"))&&!inv_contains(name,"update")&&!inv_contains(name,"proof")&&!inv_contains(name,"mui")&&!inv_contains(name,"language")&&!inv_contains(name,"actualiza")&&!inv_contains(name,"shared")&&!inv_contains(name,"interop")&&!inv_contains(name,"runtime")&&!inv_contains(name,"extensibility"))
                    inv_office_item(summary,components,name,version,"Registro de programas instalados");
            }RegCloseKey(key);
        }
    }
    if(accessErrors)inv_error(errors,"Office","lectura parcial del registro; no se consultaron licencias");
    if(strcmp(str(summary,"office_presence"),"Detectado"))set(summary,"office_presence",accessErrors?INV_UNKNOWN:"No detectado en el registro consultado");
}
#else
static void inv_office(cJSON *summary,cJSON *components,cJSON *errors);
#endif
static void inv_peripherals(cJSON *report,cJSON *components,cJSON *errors){
    const WCHAR *queries[]={L"path Win32_DesktopMonitor get Name,PNPDeviceID,MonitorManufacturer /value",L"path Win32_PointingDevice get Name,PNPDeviceID,Manufacturer /value",L"path Win32_Keyboard get Name,PNPDeviceID /value",L"path Win32_Printer get Name,PNPDeviceID,DriverName,PortName /value"};
    const char *kinds[]={"Monitor","Mouse","Teclado","Impresora"};
    cJSON *all=cJSON_CreateArray(),*items,*row,*item;int k,i,ok;cJSON_AddItemToObject(report,"peripherals",all);
    for(k=0;k<4;k++){
        items=inv_query(queries[k],kinds[k],errors,&ok);
        for(i=0;i<cJSON_GetArraySize(items)&&cJSON_GetArraySize(all)<150;i++){
            char hardware[900];const char *name,*pnp;row=cJSON_GetArrayItem(items,i);name=str(row,"Name");pnp=str(row,"PNPDeviceID");
            if(!*name||inv_contains(pnp,"RDP_")||inv_contains(name,"terminal server"))continue;
            if(k==3&&(inv_contains(name,"pdf")||inv_contains(name,"xps")||inv_contains(name,"onenote")||inv_contains(name,"evernote")||inv_contains(name,"fax")||inv_contains(name,"rustdesk")||inv_contains(name,"printhand")||inv_contains(name,"printer-tab")))continue;
            _snprintf(hardware,sizeof hardware-1,"%.400s|%.400s",*pnp?pnp:name,str(row,"PortName"));hardware[sizeof hardware-1]=0;
            item=cJSON_CreateObject();set(item,"kind",kinds[k]);set(item,"name",name);set(item,"model",k==3?str(row,"DriverName"):name);set(item,"manufacturer",k==0?str(row,"MonitorManufacturer"):str(row,"Manufacturer"));set(item,"hardware_id",hardware);set(item,"serial_number","");set(item,"connection","Otra");set(item,"source","WMI legacy; identificador PnP no es serie. Revisar fabricante, tipo y conexion.");cJSON_AddItemToArray(all,item);inv_component(components,kinds[k],row);
        }cJSON_Delete(items);
    }
}
static cJSON *inv_collect(void){
    cJSON *report=cJSON_CreateObject(),*summary=cJSON_CreateObject(),*components=cJSON_CreateArray(),*errors=cJSON_CreateArray(),*status=cJSON_CreateObject();
    cJSON *rows,*row;OSVERSIONINFOW os;MEMORYSTATUSEX mem;SYSTEM_INFO cpu;char value[150];int ok,i;double storage=0;SYSTEMTIME now;
    const char *fields[]={"manufacturer","model","cpu","serial_number","service_tag","asset_tag","ram_types","disk_types","disk_connections","disk_formats","antivirus_presence","antivirus","antivirus_status","office_presence","office_type","office_version",0};
    cJSON_AddStringToObject(report,"platform","Windows");cJSON_AddStringToObject(report,"collector_version","PRINTER-TAB " PT_TARGET_A " 0.9.3-native");cJSON_AddNumberToObject(report,"schema_version",3);
    cJSON_AddItemToObject(report,"summary",summary);cJSON_AddItemToObject(report,"components",components);cJSON_AddItemToObject(report,"errors",errors);cJSON_AddItemToObject(report,"field_status",status);
    for(i=0;fields[i];i++)set(summary,fields[i],INV_UNKNOWN);
    memset(&os,0,sizeof os);os.dwOSVersionInfoSize=sizeof os;GetVersionExW(&os);GetSystemInfo(&cpu);memset(&mem,0,sizeof mem);mem.dwLength=sizeof mem;
    sprintf(value,"%lu.%lu build %lu",os.dwMajorVersion,os.dwMinorVersion,os.dwBuildNumber);set(summary,"os_version",value);set(summary,"os",os.dwMajorVersion==5?"Windows XP / Server 2003":os.dwMajorVersion==6&&os.dwMinorVersion==1?"Windows 7":"Windows");
    cJSON_AddNumberToObject(summary,"processors",cpu.dwNumberOfProcessors);if(GlobalMemoryStatusEx(&mem))cJSON_AddNumberToObject(summary,"ram_bytes",(double)mem.ullTotalPhys);
    GetSystemTime(&now);sprintf(value,"%04u-%02u-%02uT%02u:%02u:%02uZ",now.wYear,now.wMonth,now.wDay,now.wHour,now.wMinute,now.wSecond);set(report,"collected_at",value);
    rows=inv_query(L"path Win32_ComputerSystem get Manufacturer,Model,TotalPhysicalMemory /value","Equipo",errors,&ok);row=inv_first(rows);
    inv_copy(summary,"manufacturer",row,"Manufacturer");inv_copy(summary,"model",row,"Model");if(inv_number(row,"TotalPhysicalMemory")>0){cJSON_DeleteItemFromObjectCaseSensitive(summary,"ram_bytes");cJSON_AddNumberToObject(summary,"ram_bytes",inv_number(row,"TotalPhysicalMemory"));}cJSON_Delete(rows);
    rows=inv_query(L"path Win32_OperatingSystem get Caption,Version /value","Sistema",errors,&ok);row=inv_first(rows);inv_copy(summary,"os",row,"Caption");inv_copy(summary,"os_version",row,"Version");cJSON_Delete(rows);
    rows=inv_query(L"path Win32_BIOS get SerialNumber,SMBIOSBIOSVersion /value","BIOS",errors,&ok);row=inv_first(rows);if(inv_identifier(str(row,"SerialNumber")))set(summary,"serial_number",str(row,"SerialNumber"));if(row)inv_component(components,"BIOS",row);cJSON_Delete(rows);
    rows=inv_query(L"path Win32_ComputerSystemProduct get IdentifyingNumber,UUID /value","Producto",errors,&ok);row=inv_first(rows);if(!strcmp(str(summary,"serial_number"),INV_UNKNOWN)&&inv_identifier(str(row,"IdentifyingNumber")))set(summary,"serial_number",str(row,"IdentifyingNumber"));if(row)inv_component(components,"Producto",row);cJSON_Delete(rows);
    if((inv_contains(str(summary,"manufacturer"),"dell")||inv_contains(str(summary,"manufacturer"),"alienware"))&&strcmp(str(summary,"serial_number"),INV_UNKNOWN))set(summary,"service_tag",str(summary,"serial_number"));
    rows=inv_query(L"path Win32_SystemEnclosure get SerialNumber,SMBIOSAssetTag /value","Chasis",errors,&ok);row=inv_first(rows);if(!strcmp(str(summary,"serial_number"),INV_UNKNOWN)&&inv_identifier(str(row,"SerialNumber")))set(summary,"serial_number",str(row,"SerialNumber"));if((inv_contains(str(summary,"manufacturer"),"dell")||inv_contains(str(summary,"manufacturer"),"alienware"))&&strcmp(str(summary,"serial_number"),INV_UNKNOWN))set(summary,"service_tag",str(summary,"serial_number"));if(inv_identifier(str(row,"SMBIOSAssetTag")))set(summary,"asset_tag",str(row,"SMBIOSAssetTag"));cJSON_Delete(rows);
    rows=inv_query(L"path Win32_Processor get Name,MaxClockSpeed /value","CPU",errors,&ok);for(i=0;i<cJSON_GetArraySize(rows);i++){row=cJSON_GetArrayItem(rows,i);inv_join(summary,"cpu",str(row,"Name"));inv_component(components,"CPU",row);}cJSON_Delete(rows);
    rows=inv_query(L"path Win32_PhysicalMemory get Capacity,DeviceLocator,Manufacturer,MemoryType,PartNumber,SerialNumber,Speed /value","RAM",errors,&ok);
    for(i=0;i<cJSON_GetArraySize(rows);i++){row=cJSON_GetArrayItem(rows,i);set(row,"TipoRAM",inv_ram((int)inv_number(row,"MemoryType")));inv_join(summary,"ram_types",str(row,"TipoRAM"));inv_component(components,"RAM",row);}cJSON_Delete(rows);
    rows=inv_query(L"path Win32_DiskDrive get Index,Model,Size,InterfaceType,MediaType /value","Discos",errors,&ok);
    for(i=0;i<cJSON_GetArraySize(rows);i++){const char *model;row=cJSON_GetArrayItem(rows,i);storage+=inv_number(row,"Size");model=str(row,"Model");set(row,"TipoDisco",inv_contains(model,"SSD")?"SSD (indicado en el modelo)":INV_UNKNOWN);set(row,"Formato",inv_contains(model,"M.2")?"M.2 (indicado en el modelo)":INV_UNKNOWN);inv_join(summary,"disk_types",str(row,"TipoDisco"));inv_join(summary,"disk_formats",str(row,"Formato"));inv_join(summary,"disk_connections",str(row,"InterfaceType"));inv_component(components,"Disco",row);}cJSON_Delete(rows);if(storage>0)cJSON_AddNumberToObject(summary,"storage_bytes",storage);
    rows=inv_query(os.dwMajorVersion==5?L"/namespace:\\\\root\\SecurityCenter path AntiVirusProduct get displayName /value":L"/namespace:\\\\root\\SecurityCenter2 path AntiVirusProduct get displayName /value","Antivirus",errors,&ok);
    for(i=0;i<cJSON_GetArraySize(rows);i++){row=cJSON_GetArrayItem(rows,i);if(*str(row,"displayName")){inv_join(summary,"antivirus",str(row,"displayName"));set(summary,"antivirus_presence","Registrado en Seguridad de Windows");inv_component(components,"Antivirus",row);}}
    if(ok&&!cJSON_GetArraySize(rows))set(summary,"antivirus_presence","No detectado en Seguridad de Windows");cJSON_Delete(rows);
    set(status,"antivirus_status","Un producto registrado no confirma que la proteccion este activa.");
    inv_office(summary,components,errors);
    inv_peripherals(report,components,errors);
    for(i=0;fields[i];i++)if(!strcmp(str(summary,fields[i]),INV_UNKNOWN))set(status,fields[i],"La fuente consultada no reporto este dato; no significa que el componente este ausente.");
    set(status,"antivirus_status","Un producto registrado no confirma que la proteccion este activa.");
    if(!strcmp(str(summary,"disk_types"),INV_UNKNOWN))set(status,"disk_types","Win32_DiskDrive no confirma SSD/HDD en estos sistemas; requiere revision manual.");
    if(!strcmp(str(summary,"disk_formats"),INV_UNKNOWN))set(status,"disk_formats","No se confirma formato M.2 a partir de SATA/SCSI/NVMe; requiere revision manual.");
    if(!strcmp(str(summary,"ram_types"),INV_UNKNOWN))set(status,"ram_types","El firmware/MemoryType no informa DDR; no se deduce del procesador.");
    return report;
}
