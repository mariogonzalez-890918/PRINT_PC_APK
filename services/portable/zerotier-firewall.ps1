[CmdletBinding(SupportsShouldProcess=$true)]
param([switch]$CheckOnly,[Parameter(Mandatory=$true)][string]$ProgramPath)
$ErrorActionPreference='Stop'
$ruleName='GrupoMiPan-Servicios-ZeroTier-8090'
function Result([string]$status,[string]$detail){[pscustomobject]@{status=$status;port=8090;detail=$detail}|ConvertTo-Json -Compress}
try {
 $addresses=@(Get-NetIPAddress -AddressFamily IPv4 | Where-Object {$_.InterfaceAlias -like 'ZeroTier*' -and $_.IPAddress -notlike '169.254.*'} | Select-Object -ExpandProperty IPAddress -Unique)
 if(!$addresses.Count){Result 'NO_ZEROTIER' 'No se encontro una interfaz ZeroTier con IPv4';exit 0}
 $rule=Get-NetFirewallRule -Name $ruleName -ErrorAction SilentlyContinue
 $ready=$false
 if($rule){
  $ports=Get-NetFirewallPortFilter -AssociatedNetFirewallRule $rule
  $app=Get-NetFirewallApplicationFilter -AssociatedNetFirewallRule $rule
  $address=Get-NetFirewallAddressFilter -AssociatedNetFirewallRule $rule
  $iface=Get-NetFirewallInterfaceFilter -AssociatedNetFirewallRule $rule
  $ready=([string]$rule.Enabled -eq 'True' -and [string]$rule.Action -eq 'Allow' -and [string]$rule.Direction -eq 'Inbound' -and [string]$rule.Profile -eq 'Any' -and [string]$ports.LocalPort -eq '8090' -and [string]$ports.Protocol -in @('TCP','6') -and [string]$app.Program -eq $ProgramPath -and [string]$iface.InterfaceAlias -eq 'ZeroTier*' -and @($address.RemoteAddress).Count -eq 1 -and [string]$address.RemoteAddress -eq 'LocalSubnet' -and !(Compare-Object @($address.LocalAddress|Sort-Object) @($addresses|Sort-Object)))
 }
 if($ready){Result 'READY' 'Regla de ZeroTier verificada';exit 0}
 if($CheckOnly){Result 'NEEDS_ADMIN' 'Se requiere habilitar exclusivamente TCP 8090 para Servicios por ZeroTier';exit 0}
 $admin=([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
 if(!$admin -and !$WhatIfPreference){Result 'NEEDS_ADMIN' 'Windows requiere permisos de administrador para crear la regla';exit 2}
 $spec=@{Enabled='True';Direction='Inbound';Action='Allow';Profile='Any';Protocol='TCP';LocalPort=8090;LocalAddress=$addresses;RemoteAddress='LocalSubnet';InterfaceAlias='ZeroTier*';Program=$ProgramPath}
 if($rule){$rule|Set-NetFirewallRule @spec -WhatIf:$WhatIfPreference|Out-Null}
 else{New-NetFirewallRule -Name $ruleName -DisplayName 'Grupo Mi Pan - Servicios 8090 por ZeroTier' @spec -WhatIf:$WhatIfPreference|Out-Null}
 if($WhatIfPreference){Result 'WHAT_IF' 'Simulacion; no se modifico el firewall'}else{Result 'READY' 'Regla limitada a Servicios TCP 8090 en ZeroTier creada o actualizada'}
}catch{Result 'ERROR' ('No fue posible verificar o configurar la regla: '+$_.Exception.GetType().Name);exit 1}
