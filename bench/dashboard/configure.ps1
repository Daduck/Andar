$ErrorActionPreference="Stop"
# Resolve DPAPI cmdlets from this host even when launched by PowerShell 7.
Import-Module "$PSHOME/Modules/Microsoft.PowerShell.Security/Microsoft.PowerShell.Security.psd1" -ErrorAction Stop
Set-Location -LiteralPath $PSScriptRoot
if (!(Test-Path -LiteralPath controller.json) -or (Test-Path -LiteralPath '../../.git')) {
    throw 'Run this from the private controller installation outside the checkout.'
}
if (Test-Path -LiteralPath writer.dpapi) { throw 'An encrypted key already exists' }
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()
$window = New-Object Windows.Forms.Form
$window.Text='AndarDB - Permanent status relay'
$window.FormBorderStyle='FixedDialog'
$window.StartPosition='CenterScreen'
$window.MaximizeBox=$false
$window.ClientSize=[Drawing.Size]::new(495,260)
$window.Font=[Drawing.Font]::new('Segoe UI',10)
function Add-RelayLabel($t,$y){
    $label=[Windows.Forms.Label]::new()
    $label.Text=$t
    $label.SetBounds(18,$y,465,26)
    $window.Controls.Add($label)
}
function New-RelayField($name,$y,$limit){
    $field=[Windows.Forms.TextBox]::new()
    $field.UseSystemPasswordChar=$true
    $field.AccessibleName=$name
    $field.MaxLength=$limit
    $field.SetBounds(18,$y,455,30)
    $window.Controls.Add($field)
    return $field
}
Add-RelayLabel 'AndarDB   /   Object Read and Write: andar-research-status only' 12
Add-RelayLabel 'R2 Access Key ID' 46
$idField=New-RelayField 'R2 Access Key ID' 70 33
Add-RelayLabel 'R2 Secret Access Key' 109
$secretField=New-RelayField 'R2 Secret Access Key' 133 65
Add-RelayLabel 'Store only this bucket key with Windows user encryption.' 172
$cancel=[Windows.Forms.Button]::new()
$cancel.Text='Cancel'
$cancel.SetBounds(207,210,103,34)
$cancel.DialogResult='Cancel'
$window.Controls.Add($cancel)
$window.CancelButton=$cancel
$submit=[Windows.Forms.Button]::new()
$submit.Text='Save encrypted key'
$submit.SetBounds(321,210,152,34)
$submit.DialogResult='OK'
$submit.Enabled=$false
$window.Controls.Add($submit)
$validateFields={$submit.Enabled=($idField.Text -cmatch '^[0-9a-f]{32}$' -and $secretField.Text -cmatch '^[0-9a-f]{64}$')}
$idField.Add_TextChanged($validateFields)
$secretField.Add_TextChanged($validateFields)
if($window.ShowDialog() -ne 'OK'){exit 2}
try {
    $id=ConvertTo-SecureString $idField.Text -AsPlainText -Force
    $secret=ConvertTo-SecureString $secretField.Text -AsPlainText -Force
    $idField.Clear()
    $secretField.Clear()
    $file=Join-Path $PSScriptRoot 'writer.dpapi'
    if(Test-Path -LiteralPath $file){throw "An encrypted key already exists"}
    $values=@((ConvertFrom-SecureString $id),(ConvertFrom-SecureString $secret))
    [IO.File]::WriteAllLines("$file.pending",[string[]]$values)
    [IO.File]::Move("$file.pending",$file)
    [void][Windows.Forms.MessageBox]::Show('Encrypted key saved. The relay will verify the next upload.', $window.Text)
} catch {
    [void][Windows.Forms.MessageBox]::Show('Could not confirm the save. Keep your R2 credentials available and check the relay.', $window.Text)
    exit 1
} finally {
    $window.Dispose()
    if($id){$id.Dispose()}
    if($secret){$secret.Dispose()}
}
