<#
.SYNOPSIS
    Exécute des requêtes DAX en lecture seule sur le rapport ouvert dans Power BI Desktop.

.DESCRIPTION
    Power BI Desktop héberge un moteur Analysis Services local. Le script le trouve, s'y connecte
    avec le client fourni par Desktop et renvoie le résultat en JSON. Seules les requêtes DAX
    (EVALUATE, DEFINE) et les vues de gestion (SELECT) sont acceptées : rien n'est modifié.

.EXAMPLE
    .\Interroger-Modele.ps1 -Requete 'EVALUATE ROW("Total", [Immatriculations marché])'

.EXAMPLE
    .\Interroger-Modele.ps1 -Fichier requetes.json
    Le fichier contient un objet JSON : un nom de requête et son texte DAX par entrée.
#>
[CmdletBinding()]
param(
    [string]$Requete,
    [string]$Fichier,
    [int]$Port
)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8

$paquet = Get-AppxPackage -Name 'Microsoft.MicrosoftPowerBIDesktop' | Select-Object -First 1
$dossiers = @()
if ($paquet) { $dossiers += Join-Path $paquet.InstallLocation 'bin' }
$dossiers += Join-Path $env:ProgramFiles 'Microsoft Power BI Desktop\bin'
$client = $dossiers | ForEach-Object { Join-Path $_ 'Microsoft.PowerBI.AdomdClient.dll' } |
    Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $client) { throw 'Power BI Desktop est introuvable sur ce poste.' }
[void][Reflection.Assembly]::LoadFrom($client)

if (-not $Port) {
    $moteurs = @(Get-CimInstance Win32_Process -Filter "Name='msmdsrv.exe'")
    $espaces = @(
        Join-Path $env:USERPROFILE 'Microsoft\Power BI Desktop Store App\AnalysisServicesWorkspaces'
        Join-Path $env:LOCALAPPDATA 'Microsoft\Power BI Desktop\AnalysisServicesWorkspaces'
    ) | Where-Object { Test-Path -LiteralPath $_ } | Get-ChildItem -Directory
    $ports = foreach ($espace in $espaces) {
        $actif = $moteurs | Where-Object { $_.CommandLine -and $_.CommandLine.Contains($espace.Name) }
        $trace = Join-Path $espace.FullName 'Data\msmdsrv.port.txt'
        if ($actif -and (Test-Path -LiteralPath $trace)) {
            [int][IO.File]::ReadAllText($trace, [Text.Encoding]::Unicode).Trim()
        }
    }
    $ports = @($ports)
    if ($ports.Count -eq 0) { throw 'Aucun rapport ouvert dans Power BI Desktop.' }
    if ($ports.Count -gt 1) { throw "Plusieurs rapports ouverts, préciser -Port : $($ports -join ', ')" }
    $Port = $ports[0]
}

$requetes = [ordered]@{}
if ($Fichier) {
    $texte = [IO.File]::ReadAllText((Resolve-Path -LiteralPath $Fichier), [Text.Encoding]::UTF8)
    (ConvertFrom-Json $texte).PSObject.Properties | ForEach-Object { $requetes[$_.Name] = $_.Value }
}
elseif ($Requete) { $requetes['resultat'] = $Requete }
else { throw 'Indiquer -Requete ou -Fichier.' }
foreach ($q in $requetes.Values) {
    if ($q -notmatch '^\s*(?i)(EVALUATE|DEFINE|SELECT)\b') { throw 'Requête refusée : lecture seule.' }
}

$connexion = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=localhost:$Port")
$connexion.Open()
try {
    $sortie = [ordered]@{}
    foreach ($nom in $requetes.Keys) {
        $commande = $connexion.CreateCommand()
        $commande.CommandText = $requetes[$nom]
        $chrono = [Diagnostics.Stopwatch]::StartNew()
        try {
            $lecteur = $commande.ExecuteReader()
            $lignes = New-Object Collections.Generic.List[object]
            while ($lecteur.Read()) {
                $ligne = [ordered]@{}
                for ($i = 0; $i -lt $lecteur.FieldCount; $i++) {
                    $valeur = if ($lecteur.IsDBNull($i)) { $null } else { $lecteur.GetValue($i) }
                    if ($valeur -is [datetime]) { $valeur = $valeur.ToString('yyyy-MM-dd') }
                    $ligne[$lecteur.GetName($i)] = $valeur
                }
                $lignes.Add($ligne)
            }
            $lecteur.Close()
            $sortie[$nom] = [ordered]@{ duree_ms = $chrono.ElapsedMilliseconds; lignes = $lignes.ToArray() }
        }
        catch { $sortie[$nom] = [ordered]@{ erreur = $_.Exception.GetBaseException().Message } }
    }
    ConvertTo-Json -InputObject $sortie -Depth 6 -Compress
}
finally { $connexion.Close() }
