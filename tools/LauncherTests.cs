using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Windows.Forms;
class LauncherTests {
    static void Check(bool value,string message){if(!value)throw new Exception(message);}
    [STAThread] static int Main(string[] args){
        try{
            var json=new JsonCodec();
            var input=new {email="demo@example.test",code="PT3.x",name="PC · Ejidos \"á漢\"",enabled=true,ids=new[]{"a","b"},area=(string)null};
            var data=json.Deserialize<Dictionary<string,object>>(json.Serialize(input));
            Check((string)data["name"]==input.name,"Unicode/escape");Check((bool)data["enabled"],"Boolean");Check(data["area"]==null,"Null");
            Check(((object[])data["ids"]).Length==2,"Arrays");
            var state=json.Deserialize<Dictionary<string,object>>(@"{""devices"":[{""id"":""pc1"",""enabled"":1}],""jobs"":[],""float"":1.25,""date"":""2026-12-02T12:00:00Z""}");
            Check((string)((Dictionary<string,object>)((object[])state["devices"])[0])["id"]=="pc1","Nested dictionary");
            Check(state["date"] is string,"Date remains string");Check(Convert.ToInt32(((Dictionary<string,object>)((object[])state["devices"])[0])["enabled"])==1,"Numbers");
            bool rejected=false;try{json.Deserialize<Dictionary<string,object>>("{} {}");}catch{rejected=true;}Check(rejected,"Trailing JSON");
            json.MaxJsonLength=4;rejected=false;try{json.Deserialize<Dictionary<string,object>>("{\"x\":1}");}catch{rejected=true;}Check(rejected,"Size limit");
            Check(Environment.Is64BitProcess!=(args.Length>0&&args[0]=="--x86"),"Process architecture");
            foreach(var reference in typeof(PrintPanel).Assembly.GetReferencedAssemblies())Check(!reference.Name.StartsWith("System.Web"),"No System.Web assembly");
            Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);
            using(var panel=new PrintPanel("")){Check(panel.Text.Contains("PRINTER-TAB"),"Panel construction");}
            Console.WriteLine("JSON, "+(Environment.Is64BitProcess?"x64":"x86")+", no System.Web reference and real panel constructor: OK (no services or printing)");return 0;
        }catch(Exception error){Console.Error.WriteLine(error);return 1;}
    }
}
