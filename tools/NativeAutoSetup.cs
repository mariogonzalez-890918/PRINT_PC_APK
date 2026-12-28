using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Diagnostics;
using System.IO;
using System.Security.AccessControl;
using System.Security.Principal;
using System.Text;
using System.Threading;
using System.Threading.Tasks;

static class NativeAutoSetup {
    static readonly JsonCodec Json=new JsonCodec {MaxJsonLength=1000000};
    static Dictionary<string,object> Call(string root,object data){
        var info=new ProcessStartInfo(Path.Combine(root,"runtime","python.exe"),"-u \""+Path.Combine(root,"pc","main.py")+"\" native-auto --headless") {WorkingDirectory=root,UseShellExecute=false,CreateNoWindow=true,RedirectStandardInput=true,RedirectStandardOutput=true,RedirectStandardError=true,StandardOutputEncoding=Encoding.UTF8,StandardErrorEncoding=Encoding.UTF8};
        info.EnvironmentVariables["LOCALAPPDATA"]=Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);info.EnvironmentVariables["PYTHONIOENCODING"]="utf-8";
        using(var p=Process.Start(info)){
            using(var writer=new StreamWriter(p.StandardInput.BaseStream,new UTF8Encoding(false)))writer.WriteLine(Json.Serialize(data));
            var output=p.StandardOutput.ReadToEndAsync();var error=p.StandardError.ReadToEndAsync();
            if(!p.WaitForExit(330000)){try{p.Kill();p.WaitForExit(5000);}catch{}throw new Exception("La configuración automática no confirmó su finalización. Revisa el componente antes de reintentar.");}
            Task.WaitAll(output,error);if(p.ExitCode!=0)throw new Exception(output.Result.Trim());
            return Json.Deserialize<Dictionary<string,object>>(output.Result.Trim());
        }
    }
    static Dictionary<string,object> Result(string state,string message){return new Dictionary<string,object>{{"state",state},{"message",message}};}
    public static int Elevated(string root,string job){try{Call(root,new{action="privileged",job=job});return 0;}catch{return 1;}}
    public static Dictionary<string,object> Run(string root,bool force){
        var security=new MutexSecurity();security.AddAccessRule(new MutexAccessRule(new SecurityIdentifier(WellKnownSidType.AuthenticatedUserSid,null),MutexRights.Synchronize|MutexRights.Modify,AccessControlType.Allow));security.AddAccessRule(new MutexAccessRule(new SecurityIdentifier(WellKnownSidType.BuiltinAdministratorsSid,null),MutexRights.FullControl,AccessControlType.Allow));
        bool created,locked=false;Mutex mutex;
        try{mutex=new Mutex(false,"Global\\PRINTERTAB-NativeAutoSetup-v1",out created,security);}catch(UnauthorizedAccessException){mutex=Mutex.OpenExisting("Global\\PRINTERTAB-NativeAutoSetup-v1",MutexRights.Synchronize|MutexRights.Modify);}
        using(mutex){
            try{
                try{locked=mutex.WaitOne(0);}catch(AbandonedMutexException){locked=true;}
                if(!locked)return Result("busy","El soporte nativo ya se está configurando automáticamente.");
                var reply=Call(root,new{action="begin",sid=WindowsIdentity.GetCurrent().User.Value,force=force});
                if(Convert.ToString(reply["state"])!="needs_setup")return reply;
                string job=Convert.ToString(reply["job"]);if(job.IndexOfAny(new[]{'"','\r','\n','\0'})>=0)throw new Exception("Ruta de instalación inválida.");
                try{
                    var identity=WindowsIdentity.GetCurrent();int code;
                    if(new WindowsPrincipal(identity).IsInRole(WindowsBuiltInRole.Administrator)){Call(root,new{action="progress",state="installing"});code=Elevated(root,job);}
                    else {
                        var start=new ProcessStartInfo(Path.Combine(root,"PRINTER-TAB.exe"),"--native-auto-elevated \""+job+"\""){UseShellExecute=true,Verb="runas",WorkingDirectory=root,WindowStyle=ProcessWindowStyle.Hidden};
                        using(var elevated=Process.Start(start)){Call(root,new{action="progress",state="installing"});if(!elevated.WaitForExit(360000))return Result("busy","Windows sigue preparando el soporte. No se repetirá la instalación mientras está en proceso.");code=elevated.ExitCode;}
                    }
                    return code==0?Call(root,new{action="finish",job=job}):Call(root,new{action="failed",state="error"});
                }catch(Win32Exception error){return Call(root,new{action="failed",state=error.NativeErrorCode==1223?"cancelled":"error"});}
                catch{return Call(root,new{action="failed",state="error"});}
            }finally{if(locked)mutex.ReleaseMutex();}
        }
    }
}
