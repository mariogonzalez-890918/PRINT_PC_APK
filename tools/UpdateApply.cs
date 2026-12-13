using System;
using System.Diagnostics;
using System.IO;
using System.Security.Cryptography;
using System.Text;

// Runs from the staging folder, outside the application being replaced.
class UpdateApply {
 [STAThread] static int Main(string[] args){
  if(args.Length==3&&args[0]=="--verify")return Verify(args[1],args[2])?0:2;
  if(args.Length!=4)return 2;
  string installer=args[0],expected=args[1],app=args[3],folder=Path.GetDirectoryName(installer),log=Path.Combine(folder,"apply.log");
  int code=1;bool closed=false;
  try{
   if(!Verify(installer,expected))throw new Exception("SHA256 del instalador inválido.");
   int pid;if(!int.TryParse(args[2],out pid)||pid<=0)throw new Exception("Proceso de origen inválido.");
   try{using(var parent=Process.GetProcessById(pid)){if(!parent.WaitForExit(90000))throw new Exception("La aplicación no terminó; no se instaló la actualización.");closed=true;}}catch(ArgumentException){closed=true;}
   if(!Verify(installer,expected))throw new Exception("El instalador fue modificado.");
   var start=new ProcessStartInfo(installer,"/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP- /LOG=\""+Path.Combine(folder,"setup.log")+"\""){UseShellExecute=false,CreateNoWindow=true,WorkingDirectory=folder};
   using(var process=Process.Start(start)){if(!process.WaitForExit(600000)){closed=false;throw new Exception("La instalación sigue pendiente. No se reinicia el programa mientras el instalador sigue trabajando. Revisar setup.log.");}code=process.ExitCode;}
   File.WriteAllText(log,DateTime.UtcNow.ToString("o")+" Código instalador: "+code,Encoding.UTF8);
  }catch(Exception error){File.WriteAllText(log,DateTime.UtcNow.ToString("o")+" "+error.Message,Encoding.UTF8);}
  try{File.WriteAllText(Path.Combine(folder,"apply-result.json"),"{\"exit_code\":"+code+"}",Encoding.UTF8);}catch{}
  try{if(closed&&File.Exists(app))Process.Start(new ProcessStartInfo(app,"agent"){UseShellExecute=false,WorkingDirectory=Path.GetDirectoryName(app)});}catch{}
  return code;
 }
 static bool Verify(string path,string expected){
  if(expected.Length!=64||!File.Exists(path)||new FileInfo(path).Length>100L*1024*1024)return false;
  using(var hash=SHA256.Create())using(var file=File.OpenRead(path)){return BitConverter.ToString(hash.ComputeHash(file)).Replace("-","").Equals(expected,StringComparison.OrdinalIgnoreCase);}
 }
}
