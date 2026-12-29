using System;
using System.Collections;
using System.IO;
using System.Reflection;
using System.Text.RegularExpressions;

static class NativeFirewall {
    static object Get(object obj,string name){return obj.GetType().InvokeMember(name,BindingFlags.GetProperty,null,obj,null);}
    static void Set(object obj,string name,object value){obj.GetType().InvokeMember(name,BindingFlags.SetProperty,null,obj,new[]{value});}
    static bool SameApplication(string app,string exe){try{return !String.IsNullOrEmpty(app)&&String.Equals(Path.GetFullPath(Environment.ExpandEnvironmentVariables(app.Trim('"'))),exe,StringComparison.OrdinalIgnoreCase);}catch{return false;}}
    public static int Run(string executable,string scope,bool vnc=false){
        try {
            string exe=Path.GetFullPath(executable);bool trusted=false;
            foreach(string variable in new[]{"ProgramW6432","ProgramFiles","ProgramFiles(x86)"}){string folder=Environment.GetEnvironmentVariable(variable);if(!String.IsNullOrEmpty(folder)&&String.Equals(exe,Path.GetFullPath(Path.Combine(folder,vnc?"TightVNC":"RustDesk",vnc?"tvnserver.exe":"rustdesk.exe")),StringComparison.OrdinalIgnoreCase))trusted=true;}
            if(!trusted||!File.Exists(exe)||(File.GetAttributes(exe)&FileAttributes.ReparsePoint)!=0||(File.GetAttributes(Path.GetDirectoryName(exe))&FileAttributes.ReparsePoint)!=0)return 1;
            if(scope.Length>500)return 1;
            foreach(string part in scope.Split(',')){if(part=="LocalSubnet"||part=="10.0.0.0/8"||part=="26.0.0.0/8")continue;if(!Regex.IsMatch(part,@"^(?:\d{1,3}\.){3}0/24$"))return 1;System.Net.IPAddress ip;if(!System.Net.IPAddress.TryParse(part.Split('/')[0],out ip))return 1;}
            object policy=Activator.CreateInstance(Type.GetTypeFromProgID("HNetCfg.FwPolicy2")),rules=Get(policy,"Rules");
            // An installer can create broader provider rules. Restrict those too;
            // adding a narrow rule alone would not override a broad allow rule.
            foreach(object rule in (IEnumerable)rules){string app=Convert.ToString(Get(rule,"ApplicationName"));if(SameApplication(app,exe)&&Convert.ToInt32(Get(rule,"Direction"))==1&&Convert.ToInt32(Get(rule,"Action"))==1)Set(rule,"RemoteAddresses",scope);}
            object own=Activator.CreateInstance(Type.GetTypeFromProgID("HNetCfg.FWRule"));Set(own,"Name",vnc?"PRINTER-TAB VNC LAN VPN":"PRINTER-TAB Soporte nativo LAN VPN");Set(own,"Description","Componente nativo preparado por TI; solo redes locales y VPN autorizadas.");Set(own,"ApplicationName",exe);Set(own,"Protocol",6);Set(own,"LocalPorts",vnc?"5900":"21118");Set(own,"RemoteAddresses",scope);Set(own,"Direction",1);Set(own,"Profiles",7);Set(own,"Action",1);Set(own,"Enabled",true);rules.GetType().InvokeMember("Add",BindingFlags.InvokeMethod,null,rules,new[]{own});return 0;
        } catch {return 1;}
    }
}
