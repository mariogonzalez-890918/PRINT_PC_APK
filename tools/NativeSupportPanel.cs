using System;
using System.Collections.Generic;
using System.Drawing;
using System.Threading.Tasks;
using System.Windows.Forms;
using System.Text.RegularExpressions;
using System.Diagnostics;

class NativeSupportPanel : Form {
    readonly Func<object,Task<string>> bridge;
    readonly JsonCodec json=new JsonCodec {MaxJsonLength=2000000};
    readonly TextBox server=new TextBox(),email=new TextBox(),password=new TextBox(),search=new TextBox();
    readonly Label status=new Label();readonly ListView devices=new ListView();
    readonly List<Dictionary<string,object>> rows=new List<Dictionary<string,object>>();
    readonly FlowLayoutPanel actions=new FlowLayoutPanel();string expected="",selected="";bool busy;readonly Timer refreshTimer=new Timer {Interval=15000};
    public NativeSupportPanel(Func<object,Task<string>> call,string url,string account,string initial) {
        bridge=call;Text="PRINTER-TAB · Soporte técnico nativo";Size=new Size(1080,780);MinimumSize=new Size(850,650);StartPosition=FormStartPosition.CenterParent;Font=new Font("Segoe UI",10);BackColor=Color.FromArgb(241,245,250);
        Uri link;if(Uri.TryCreate(initial,UriKind.Absolute,out link)&&link.Scheme=="printer-tab"&&link.Host=="support") {
            string id=link.AbsolutePath.Trim('/');if(Regex.IsMatch(id,"^[A-Za-z0-9_-]{1,80}$"))selected=id;
            var match=Regex.Match(link.Query,"(?:^|[?&])server=([A-Za-z0-9_-]{1,80})(?:&|$)");if(match.Success)expected=match.Groups[1].Value;
        }
        var layout=new TableLayoutPanel {Dock=DockStyle.Fill,Padding=new Padding(20),ColumnCount=1,RowCount=7};Controls.Add(layout);
        foreach(int h in new[]{64,100,50,50,0,65,65})layout.RowStyles.Add(new RowStyle(h==0?SizeType.Percent:SizeType.Absolute,h==0?100:h));
        layout.Controls.Add(new Label {Text="Soporte técnico · PCs y tablets\nCliente nativo RustDesk · conexión directa LAN / ZeroTier / Radmin",Dock=DockStyle.Fill,ForeColor=Color.FromArgb(18,52,88),Font=new Font("Segoe UI",13,FontStyle.Bold)},0,0);
        var login=new TableLayoutPanel {Dock=DockStyle.Fill,ColumnCount=3,RowCount=2};foreach(string name in new[]{"Servidor PRINTER-TAB","Correo administrador","Contraseña de soporte remoto"})login.Controls.Add(new Label {Text=name,AutoSize=true});
        server.Text=url;email.Text=account;password.UseSystemPasswordChar=true;foreach(TextBox box in new[]{server,email,password}){box.Width=300;login.Controls.Add(box);}layout.Controls.Add(login,0,1);
        var auth=new FlowLayoutPanel {Dock=DockStyle.Fill};Add(auth,"Entrar / recordar 30 días",async()=>{await Call(new{action="login",url=server.Text.Trim(),email=email.Text.Trim(),password=password.Text});password.Clear();await RefreshDevices();});Add(auth,"Cerrar sesión",async()=>{await Call(new{action="forget"});refreshTimer.Stop();rows.Clear();Render();status.Text="Sesión local retirada.";});layout.Controls.Add(auth,0,2);
        Add(auth,"Cambiar claves",()=>{Uri destination;if(!Uri.TryCreate(server.Text.Trim(),UriKind.Absolute,out destination)||(destination.Scheme!="http"&&destination.Scheme!="https")||destination.UserInfo.Length>0)throw new Exception("Indica el servidor PRINTER-TAB.");Process.Start(new ProcessStartInfo(destination.GetLeftPart(UriPartial.Authority)+"/soporte"){UseShellExecute=true});return Task.FromResult(0);});
        search.Dock=DockStyle.Fill;search.TextChanged+=(s,e)=>Render();layout.Controls.Add(search,0,3);
        devices.Dock=DockStyle.Fill;devices.View=View.Details;devices.FullRowSelect=true;devices.MultiSelect=false;devices.HideSelection=false;devices.DoubleClick+=async(s,e)=>await Execute(()=>Connect(false));foreach(var c in new[]{new object[]{"Equipo",270},new object[]{"Sucursal",150},new object[]{"Tipo",85},new object[]{"LAN / VPN",220},new object[]{"Soporte",160}})devices.Columns.Add((string)c[0],(int)c[1]);layout.Controls.Add(devices,0,4);
        actions.Dock=DockStyle.Fill;Add(actions,"Actualizar lista",RefreshDevices);Add(actions,"Conectar",()=>Connect(false));Add(actions,"Enviar / recibir archivos",()=>Connect(true));Add(actions,"Retirar registro",Remove);layout.Controls.Add(actions,0,5);
        Add(actions,"Reintentar automática",async()=>{var result=await Task.Run(()=>NativeAutoSetup.Run(AppDomain.CurrentDomain.BaseDirectory,true));status.Text=Convert.ToString(result["message"]);});
        status.Dock=DockStyle.Fill;status.ForeColor=Color.FromArgb(18,52,88);status.Text="La sesión se guarda cifrada por Windows. El acceso requiere ser administrador de PRINTER-TAB.";layout.Controls.Add(status,0,6);
        var menu=new ContextMenuStrip();menu.Items.Add("Preparar soporte de ESTA PC",null,async(s,e)=>await Execute(async()=>{if(MessageBox.Show(this,"Se instalará el componente RustDesk y se habilitará el puerto 21118 solo para LAN/VPN, con una contraseña propia del equipo. Requiere abrir PRINTER-TAB como administrador una vez. ¿Preparar esta PC?","Preparación de soporte",MessageBoxButtons.YesNo)!=DialogResult.Yes)return;var result=await Call(new{action="prepare"});status.Text=Convert.ToString(result["message"]);await RefreshDevices();}));menu.Items.Add("Desactivar soporte de ESTA PC",null,async(s,e)=>await Execute(async()=>{if(MessageBox.Show(this,"Se deshabilitará el acceso nativo directo en ESTA PC.","Desactivar soporte",MessageBoxButtons.OKCancel)!=DialogResult.OK)return;var r=await Call(new{action="disable"});status.Text=Convert.ToString(r["message"]);}));
        var setup=new Button {Text="Opciones avanzadas ▾",AutoSize=true,Height=36};setup.Click+=(s,e)=>menu.Show(setup,0,setup.Height);actions.Controls.Add(setup);
        refreshTimer.Tick+=async(s,e)=>{if(busy||!Visible)return;busy=true;try{await RefreshDevices();}catch(Exception error){status.Text=error.Message;}finally{busy=false;}};FormClosed+=(s,e)=>refreshTimer.Dispose();
        Shown+=async(s,e)=>{try{await RefreshDevices();refreshTimer.Start();}catch{status.Text="Entra con tu correo administrador y la contraseña REMOTA. Se define aparte en la consola; no es la contraseña de PRINTER-TAB.";}};
    }
    void Add(FlowLayoutPanel row,string title,Func<Task> action){var button=new Button {Text=title,AutoSize=true,Height=36,Margin=new Padding(0,4,8,4),BackColor=Color.White};button.Click+=async(s,e)=>await Execute(action);row.Controls.Add(button);}
    async Task Execute(Func<Task> action){if(busy)return;busy=true;UseWaitCursor=true;try{await action();}catch(Exception error){status.Text=error.Message;MessageBox.Show(this,error.Message,"PRINTER-TAB · Soporte técnico");}finally{busy=false;UseWaitCursor=false;}}
    async Task<Dictionary<string,object>> Call(object data){return json.Deserialize<Dictionary<string,object>>(await bridge(data));}
    async Task RefreshDevices(){var data=await Call(new{action="list",server_id=expected});rows.Clear();foreach(object item in (object[])data["devices"])rows.Add((Dictionary<string,object>)item);server.Text=Convert.ToString(data["url"]);email.Text=Convert.ToString(data["email"]);Render();refreshTimer.Start();status.Text="Haz doble clic en el equipo para conectar por LAN o VPN. La lista se actualiza automáticamente. Las tablets necesitan autorizar pantalla y control en Android.";}
    void Render(){if(devices.SelectedItems.Count==1)selected=Convert.ToString(((Dictionary<string,object>)devices.SelectedItems[0].Tag)["id"]);devices.Items.Clear();foreach(var row in rows){string name=Convert.ToString(row["name"]),branch=Convert.ToString(row["branch"]);if(!(name+" "+branch).ToLowerInvariant().Contains(search.Text.ToLowerInvariant()))continue;var ips=new List<string>();foreach(object ip in (object[])row["addresses"])ips.Add(Convert.ToString(ip));bool ready=Convert.ToBoolean(row["native_ready"]);var item=new ListViewItem(new[]{name,branch,Convert.ToString(row["role"])=="pc"?"PC":"Tablet",String.Join(", ",ips),ready?"Preparado":row.ContainsKey("native_status")?Convert.ToString(row["native_status"]):"Por preparar"});item.Tag=row;devices.Items.Add(item);if(Convert.ToString(row["id"])==selected)item.Selected=true;}}
    Dictionary<string,object> Selected(){if(devices.SelectedItems.Count!=1)throw new Exception("Selecciona un equipo.");return (Dictionary<string,object>)devices.SelectedItems[0].Tag;}
    async Task Connect(bool files){var row=Selected();var result=await Call(new{action="connect",device=row["id"],files=files,server_id=expected});status.Text=Convert.ToString(result["message"]);}
    async Task Remove(){var row=Selected();if(MessageBox.Show(this,"Retirar este registro de la consola no corta una conexión nativa existente. Para deshabilitar el acceso, usa Desactivar soporte en el equipo. ¿Retirar el registro de "+row["name"]+"?","Directorio de soporte",MessageBoxButtons.YesNo)!=DialogResult.Yes)return;await Call(new{action="remove",device=row["id"],server_id=expected});await RefreshDevices();}
}
