using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Security.AccessControl;
using System.Security.Cryptography;
using System.Security.Principal;
using System.ServiceProcess;
using System.Text;
using Microsoft.Win32;

// Vendor interoperability only. The legacy VNC password encoding is NOT a vault.
// Persistent controller secrets remain protected by DPAPI; temporary viewer files
// have an explicit user-only ACL and are deleted when the viewer exits.
static class VncTools {
    static RegistryView View {get{return Environment.Is64BitProcess?RegistryView.Registry64:RegistryView.Registry32;}}
    static byte[] Encoded(string password){
        if(password==null||password.Length<4)throw new Exception("Credencial VNC incompleta.");
        byte[] block=new byte[8];Encoding.ASCII.GetBytes(password.Substring(0,Math.Min(8,password.Length))).CopyTo(block,0);
        using(var des=DES.Create()){des.Mode=CipherMode.ECB;des.Padding=PaddingMode.None;des.Key=new byte[]{232,74,214,96,196,114,26,224};using(var crypt=des.CreateEncryptor())return crypt.TransformFinalBlock(block,0,8);}
    }
    static string Hash(string password){using(var sha=SHA256.Create())return Convert.ToBase64String(sha.ComputeHash(Encoding.UTF8.GetBytes(password)));}
    static RegistrySecurity SecretAcl(){var acl=new RegistrySecurity();acl.SetAccessRuleProtection(true,false);foreach(var sid in new[]{new SecurityIdentifier(WellKnownSidType.LocalSystemSid,null),new SecurityIdentifier(WellKnownSidType.BuiltinAdministratorsSid,null)})acl.AddAccessRule(new RegistryAccessRule(sid,RegistryRights.FullControl,InheritanceFlags.ContainerInherit,PropagationFlags.None,AccessControlType.Allow));return acl;}
    static void PrivateFolder(string folder){Directory.CreateDirectory(folder);var acl=new DirectorySecurity();acl.SetAccessRuleProtection(true,false);foreach(var sid in new[]{WindowsIdentity.GetCurrent().User,new SecurityIdentifier(WellKnownSidType.LocalSystemSid,null),new SecurityIdentifier(WellKnownSidType.BuiltinAdministratorsSid,null)})acl.AddAccessRule(new FileSystemAccessRule(sid,FileSystemRights.FullControl,InheritanceFlags.ContainerInherit|InheritanceFlags.ObjectInherit,PropagationFlags.None,AccessControlType.Allow));new DirectoryInfo(folder).SetAccessControl(acl);}
    public static int Run(string mode){
        try{
            string input=Console.In.ReadLine();if(input==null||input.Length>10000)return 1;
            var data=new JsonCodec().Deserialize<Dictionary<string,object>>(input);string password=Convert.ToString(data["password"]);
            if(mode=="--vnc-encode"){Console.WriteLine(BitConverter.ToString(Encoded(password)).Replace("-","").ToLowerInvariant());return 0;}
            if(mode=="--vnc-viewer")return Viewer(data,password);
            if(!new WindowsPrincipal(WindowsIdentity.GetCurrent()).IsInRole(WindowsBuiltInRole.Administrator))return 1;
            using(var machine=RegistryKey.OpenBaseKey(RegistryHive.LocalMachine,View)){
                using(var marker=machine.OpenSubKey(@"SOFTWARE\PRINTER-TAB\VNC")){
                    bool owned=marker!=null&&Convert.ToString(marker.GetValue("CredentialBinding"))==Hash(password);
                    using(var existing=machine.OpenSubKey(@"SOFTWARE\TightVNC\Server"))if(existing!=null&&!owned)return 2;
                }
                if(mode=="--vnc-disable"){
                    using(var key=machine.OpenSubKey(@"SOFTWARE\TightVNC\Server",true)){if(key==null)return 1;key.SetValue("AcceptRfbConnections",0,RegistryValueKind.DWord);}
                    using(var service=new ServiceController("tvnserver")){if(service.Status!=ServiceControllerStatus.Stopped){service.Stop();service.WaitForStatus(ServiceControllerStatus.Stopped,TimeSpan.FromSeconds(20));}}return 0;
                }
                if(mode=="--vnc-enable"){
                    using(var key=machine.OpenSubKey(@"SOFTWARE\TightVNC\Server",true)){if(key==null)return 1;key.SetValue("AcceptRfbConnections",1,RegistryValueKind.DWord);}
                    using(var service=new ServiceController("tvnserver")){if(service.Status!=ServiceControllerStatus.Stopped){service.Stop();service.WaitForStatus(ServiceControllerStatus.Stopped,TimeSpan.FromSeconds(20));}service.Start();service.WaitForStatus(ServiceControllerStatus.Running,TimeSpan.FromSeconds(20));}return 0;
                }
                if(mode!="--vnc-configure")return 1;
                using(var key=machine.CreateSubKey(@"SOFTWARE\TightVNC\Server",RegistryKeyPermissionCheck.ReadWriteSubTree,RegistryOptions.None,SecretAcl())){
                    key.SetValue("Password",Encoded(password),RegistryValueKind.Binary);
                    key.SetValue("ControlPassword",Encoded(password.Length>=8?password.Substring(password.Length-8):password),RegistryValueKind.Binary);
                    foreach(var pair in new Dictionary<string,int>{{"UseVncAuthentication",1},{"UseControlAuthentication",1},{"AcceptRfbConnections",0},{"AcceptHttpConnections",0},{"RfbPort",5900},{"LoopbackOnly",0},{"AllowLoopback",1},{"RunControlInterface",1},{"QueryTimeout",0},{"AlwaysShared",1},{"DisconnectClients",0}})key.SetValue(pair.Key,pair.Value,RegistryValueKind.DWord);
                }
                using(var marker=machine.CreateSubKey(@"SOFTWARE\PRINTER-TAB\VNC",RegistryKeyPermissionCheck.ReadWriteSubTree,RegistryOptions.None,SecretAcl()))marker.SetValue("CredentialBinding",Hash(password));
            }
            return 0;
        }catch{return 1;}
    }
    static int Viewer(Dictionary<string,object> data,string password){
        string host=Convert.ToString(data["host"]);System.Net.IPAddress ip;if(!System.Net.IPAddress.TryParse(host,out ip)||ip.AddressFamily!=System.Net.Sockets.AddressFamily.InterNetwork)return 1;
        int port=Convert.ToInt32(data["port"]);if(port<1||port>65535)return 1;
        string folder=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"JADPrint","vnc-viewer",Guid.NewGuid().ToString("N"));PrivateFolder(folder);string file=Path.Combine(folder,"session.vnc");
        try{
            File.WriteAllText(file,"[connection]\r\nhost="+host+"\r\nport="+port+"\r\npassword="+BitConverter.ToString(Encoded(password)).Replace("-","").ToLowerInvariant()+"\r\n[options]\r\n",Encoding.ASCII);
            string viewer=Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"vnc","tvnviewer.exe");
            using(var process=Process.Start(new ProcessStartInfo(viewer,"-optionsfile=\""+file+"\" -encoding=tight -compressionlevel=2 -jpegimagequality=6"){UseShellExecute=false,WorkingDirectory=Path.GetDirectoryName(viewer)})){process.WaitForExit();return process.ExitCode;}
        }finally{try{File.Delete(file);Directory.Delete(folder);}catch{}}
    }
}
