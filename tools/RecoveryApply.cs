using System;
using System.IO;
using System.Text;
using System.Linq;
using System.Diagnostics;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using System.Collections.Generic;

// Program files only. Account, inventory and printer permissions live elsewhere.
class RecoveryApply {
 static string Root(string value){string p=Path.GetFullPath(value).TrimEnd(Path.DirectorySeparatorChar);if(Path.GetPathRoot(p).TrimEnd('\\')==p)throw new Exception("Carpeta de aplicación inválida.");CheckParents(p);return p;}
 static void CheckParents(string p){for(var d=new DirectoryInfo(p);d!=null;d=d.Parent)if(d.Exists&&(d.Attributes&FileAttributes.ReparsePoint)!=0)throw new Exception("No se admiten enlaces en la recuperación.");}
 static string Store(string root){return Path.Combine(Path.GetDirectoryName(root),"PRINTER-TAB-rollback");}
 static string Hash(string p){using(var h=SHA256.Create())using(var f=File.OpenRead(p))return BitConverter.ToString(h.ComputeHash(f)).Replace("-","");}
 static string B64(string s){return Convert.ToBase64String(Encoding.UTF8.GetBytes(s));}
 static string Un64(string s){return Encoding.UTF8.GetString(Convert.FromBase64String(s));}
 public static string Version(string root){string p=Path.Combine(root,"pc","version.py");if(!File.Exists(p))return "";var m=Regex.Match(File.ReadAllText(p,Encoding.UTF8),"VERSION\\s*=\\s*['\"]([0-9]+\\.[0-9]+\\.[0-9]+)['\"]");return m.Success?m.Groups[1].Value:"";}
 static IEnumerable<string> Files(string root){CheckParents(root);foreach(string f in Directory.GetFiles(root)){if((File.GetAttributes(f)&FileAttributes.ReparsePoint)!=0)throw new Exception("Archivo enlazado en la aplicación.");yield return f;}foreach(string d in Directory.GetDirectories(root))foreach(string f in Files(d))yield return f;}
 static string Inside(string root,string rel){if(Path.IsPathRooted(rel)||rel.Split('\\','/').Any(x=>x==".."||x==""))throw new Exception("Ruta de respaldo inválida.");string p=Path.GetFullPath(Path.Combine(root,rel));if(!p.StartsWith(root+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase))throw new Exception("Ruta fuera del respaldo.");CheckParents(Path.GetDirectoryName(p));return p;}
 static void Snapshot(string root,string targetVersion){
  if(!File.Exists(Path.Combine(root,"PRINTER-TAB.exe")))return;
  string version=Version(root);if(version=="")throw new Exception("No se pudo identificar la versión instalada; se conserva sin actualizar.");
  if(targetVersion!=""&&new System.Version(version)>new System.Version(targetVersion))throw new Exception("La versión instalada es "+version+". Se conserva: el instalador "+targetVersion+" es anterior.");
  string store=Store(root);CheckParents(store);Directory.CreateDirectory(store);string id=Guid.NewGuid().ToString("N"),stage=Path.Combine(store,id);Directory.CreateDirectory(stage);
  var manifest=new List<string>{"PRINTER-TAB-RECOVERY-1",B64(root),B64(version)};long bytes=0;int count=0;
  foreach(string file in Files(root)){if(++count>20000||(bytes+=new FileInfo(file).Length)>1024L*1024*1024)throw new Exception("Respaldo demasiado grande; no se actualizó.");string rel=file.Substring(root.Length+1),target=Inside(stage,rel);Directory.CreateDirectory(Path.GetDirectoryName(target));File.Copy(file,target,false);string hash=Hash(file);if(Hash(target)!=hash)throw new Exception("El programa cambió durante el respaldo; cierra sus procesos.");manifest.Add(hash+"\t"+B64(rel));}
  File.WriteAllLines(Path.Combine(stage,"manifest.txt"),manifest,Encoding.UTF8);
  string pointer=Path.Combine(store,"latest.txt"),temp=pointer+".new";File.WriteAllText(temp,id,Encoding.ASCII);if(File.Exists(pointer))File.Replace(temp,pointer,null);else File.Move(temp,pointer);
 }
 static string Manifest(string root,out string stage,out string[] lines){string store=Store(root);CheckParents(store);string id=File.ReadAllText(Path.Combine(store,"latest.txt")).Trim();if(!Regex.IsMatch(id,"^[a-f0-9]{32}$"))throw new Exception("Identificador de respaldo inválido.");stage=Path.Combine(store,id);CheckParents(stage);lines=File.ReadAllLines(Path.Combine(stage,"manifest.txt"),Encoding.UTF8);if(lines.Length<4||lines[0]!="PRINTER-TAB-RECOVERY-1"||!Un64(lines[1]).Equals(root,StringComparison.OrdinalIgnoreCase))throw new Exception("El respaldo corresponde a otra instalación.");return Un64(lines[2]);}
 static string Restore(string root,bool apply=true){string stage;string[] lines;string version=Manifest(root,out stage,out lines);var files=new List<Tuple<string,string>>();
  foreach(string line in lines.Skip(3)){string[] p=line.Split('\t');if(p.Length!=2||!Regex.IsMatch(p[0],"^[A-F0-9]{64}$"))throw new Exception("Manifiesto dañado.");string rel=Un64(p[1]),source=Inside(stage,rel);if(Hash(source)!=p[0])throw new Exception("El respaldo fue modificado. No se cambió la instalación.");Inside(root,rel);files.Add(Tuple.Create(rel,source));}
  if(!apply)return version;
  // Verify every backup file and check locks before changing the installation.
  foreach(var item in files){string target=Inside(root,item.Item1);if(File.Exists(target))using(var f=new FileStream(target,FileMode.Open,FileAccess.ReadWrite,FileShare.None)){} }

  foreach(var item in files){string target=Inside(root,item.Item1);Directory.CreateDirectory(Path.GetDirectoryName(target));File.Copy(item.Item2,target,true);}
  if(Version(root)!=version)throw new Exception("No se pudo verificar la versión restaurada.");return version;
 }
 static void Receipt(){try{string home=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"JADPrint","agent"),source=Path.Combine(home,"last-applied-update.json");CheckParents(home);if(File.Exists(source)&&(File.GetAttributes(source)&FileAttributes.ReparsePoint)==0&&new FileInfo(source).Length<1024*1024)File.Copy(source,Path.Combine(home,"update-ready.json"),true);}catch{}}
 static void Wait(string arg){int pid;if(!int.TryParse(arg,out pid)||pid<=0)throw new Exception("Proceso inválido.");try{using(var p=Process.GetProcessById(pid)){if(!p.WaitForExit(90000))throw new Exception("El programa sigue abierto; no se restauró.");}}catch(ArgumentException){}}
 [STAThread] static int Main(string[] args){
  try{try{Console.SetOut(new StreamWriter(Console.OpenStandardOutput(),new UTF8Encoding(false)){AutoFlush=true});Console.SetError(new StreamWriter(Console.OpenStandardError(),new UTF8Encoding(false)){AutoFlush=true});}catch{}
   if(args.Length<2)return 2;string root=Root(args[1]);
   if(args[0]=="--recover"){Restore(root,false);string folder=Path.Combine(Path.GetTempPath(),"PRINTER-TAB-Recovery-"+Guid.NewGuid().ToString("N"));Directory.CreateDirectory(folder);string helper=Path.Combine(folder,"RecoveryApply.exe");File.Copy(System.Reflection.Assembly.GetExecutingAssembly().Location,helper);Process.Start(new ProcessStartInfo(helper,"--restore \""+root+"\" "+(args.Length>2?args[2]:Process.GetCurrentProcess().Id.ToString())){UseShellExecute=false,CreateNoWindow=true,WorkingDirectory=folder});return 0;}
   if(args[0]=="--snapshot"){Snapshot(root,args.Length>2?args[2]:"");return 0;}
   if(args[0]=="--version"){Console.Write(Version(root));return 0;}
   if(args[0]=="--check"){Console.Write(Restore(root,false));return 0;}
   if(args[0]=="--restore-only"){Restore(root);return 0;}
   if(args[0]=="--restore"&&args.Length==3){Wait(args[2]);Restore(root);Receipt();Process.Start(new ProcessStartInfo(Path.Combine(root,"PRINTER-TAB.exe")){UseShellExecute=false,WorkingDirectory=root});return 0;}
   return 2;
  }catch(Exception e){try{Console.Error.WriteLine(e.Message);if(args.Length>0&&(args[0]=="--restore"||args[0]=="--recover"))System.Windows.Forms.MessageBox.Show(e.Message,"PRINTER-TAB · Recuperación");}catch{}return 1;}
 }
}
