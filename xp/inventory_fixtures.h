/* Synthetic inventory only: test binaries never query the developer PC's WMI/Office. */
static int fixture_missing;
static char *inv_wmic(const WCHAR *args){
    const char *s="";char *copy;
    if(fixture_missing)return 0;
    if(wcsstr(args,L"Win32_ComputerSystem get"))s="\r\nManufacturer=Dell Inc.\r\nModel=Fixture PC\r\nTotalPhysicalMemory=8589934592\r\n\r\n";
    else if(wcsstr(args,L"Win32_OperatingSystem"))s="Caption=Windows fixture\r\nVersion=6.1.7601\r\n";
    else if(wcsstr(args,L"Win32_BIOS"))s="SerialNumber=TAG1234\r\nSMBIOSBIOSVersion=A01\r\n";
    else if(wcsstr(args,L"Win32_ComputerSystemProduct"))s="IdentifyingNumber=TAG1234\r\nUUID=fixture-uuid\r\n";
    else if(wcsstr(args,L"Win32_SystemEnclosure"))s="SMBIOSAssetTag=ASSET01\r\n";
    else if(wcsstr(args,L"Win32_Processor"))s="MaxClockSpeed=2400\r\nName=CPU fixture\r\n";
    else if(wcsstr(args,L"Win32_PhysicalMemory"))s="Capacity=4294967296\r\r\nDeviceLocator=DIMM1\r\r\nMemoryType=24\r\r\nSerialNumber=RAM1\r\r\n\r\r\nCapacity=4294967296\r\nDeviceLocator=DIMM2\r\nMemoryType=24\r\nSerialNumber=RAM2\r\n";
    else if(wcsstr(args,L"Win32_DiskDrive"))s="Index=0\r\nInterfaceType=SCSI\r\nMediaType=Fixed hard disk media\r\nModel=SSD fixture\r\nSize=500000000000\r\n\r\nIndex=1\r\nInterfaceType=IDE\r\nMediaType=Fixed hard disk media\r\nModel=Unknown fixture\r\nSize=1000000000000\r\n";
    else if(wcsstr(args,L"Win32_DesktopMonitor"))s="Name=Monitor fixture\r\nPNPDeviceID=DISPLAY/fixture\r\nMonitorManufacturer=Dell\r\n";
    else if(wcsstr(args,L"Win32_PointingDevice"))s="Name=Mouse fixture\r\nPNPDeviceID=HID/mouse\r\n";
    else if(wcsstr(args,L"Win32_Keyboard"))s="Name=Keyboard fixture\r\nPNPDeviceID=HID/keyboard\r\n";
    else if(wcsstr(args,L"Win32_Printer"))s="Name=bixo fixture\r\nDriverName=BIXOLON\r\nPortName=USB001\r\n";
    else if(wcsstr(args,L"AntiVirusProduct"))s="displayName=Antivirus fixture\r\n";
    copy=(char*)malloc(strlen(s)+1);strcpy(copy,s);return copy;
}
static void inv_office(cJSON *summary,cJSON *components,cJSON *errors){
    if(fixture_missing){inv_error(errors,"Office","synthetic unavailable registry");return;}
    inv_office_item(summary,components,"Microsoft Office Professional Plus 2010","14.0.7268.5000","Synthetic registry");
}
static int inventory_fixture_tests(void){
    cJSON *report,*summary,*rows,*component;char *decoded;
    BYTE utf16[]={255,254,'M',0,'o',0,'d',0,'e',0,'l',0,'=',0,'P',0,0xf3,0,'r',0,'\r',0,'\n',0};
    decoded=inv_decode(utf16,sizeof utf16);CHECK(decoded&&strstr(decoded,"P\303\263r"));rows=inv_parse(decoded);CHECK(cJSON_GetArraySize(rows)==1);cJSON_Delete(rows);free(decoded);
    CHECK(inv_ram(20)&&!strcmp(inv_ram(21),"DDR2")&&!strcmp(inv_ram(24),"DDR3"));CHECK(!inv_identifier("To Be Filled By O.E.M.")&&!inv_identifier("000000"));
    report=inv_collect();summary=cJSON_GetObjectItem(report,"summary");
    CHECK(!strcmp(str(summary,"serial_number"),"TAG1234"));CHECK(!strcmp(str(summary,"service_tag"),"TAG1234"));CHECK(!strcmp(str(summary,"asset_tag"),"ASSET01"));
    CHECK(!strcmp(str(summary,"ram_types"),"DDR3"));CHECK(cJSON_GetObjectItem(summary,"ram_bytes")->valuedouble==8589934592.0);
    CHECK(cJSON_GetObjectItem(summary,"storage_bytes")->valuedouble==1500000000000.0);
    CHECK(strstr(str(summary,"disk_types"),"SSD")&&!strstr(str(summary,"disk_types"),"HDD"));CHECK(!strcmp(str(summary,"disk_formats"),INV_UNKNOWN));
    CHECK(!strcmp(str(summary,"antivirus"),"Antivirus fixture"));CHECK(!strcmp(str(summary,"antivirus_status"),INV_UNKNOWN));
    CHECK(!strcmp(str(summary,"office_type"),"Microsoft Office Professional Plus 2010"));CHECK(!strcmp(str(summary,"office_version"),"14.0.7268.5000"));
    CHECK(cJSON_GetArraySize(cJSON_GetObjectItem(report,"peripherals"))==4);
    rows=cJSON_GetObjectItem(report,"components");CHECK(cJSON_GetArraySize(rows)==13);component=cJSON_GetArrayItem(rows,0);CHECK(cJSON_IsObject(cJSON_GetObjectItem(component,"data")));cJSON_Delete(report);
    fixture_missing=1;report=inv_collect();summary=cJSON_GetObjectItem(report,"summary");CHECK(!strcmp(str(summary,"serial_number"),INV_UNKNOWN));CHECK(!strcmp(str(summary,"office_presence"),INV_UNKNOWN));CHECK(!strcmp(str(summary,"antivirus_presence"),INV_UNKNOWN));CHECK(cJSON_GetArraySize(cJSON_GetObjectItem(report,"errors"))>=9);cJSON_Delete(report);fixture_missing=0;
    return 0;
}
