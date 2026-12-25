<#
.SYNOPSIS
    Instalador interactivo para personalizar e instalar tu estudio local de edición de video con IA (suite de 12 skills vs-* + scripts Python local-first).
.PARAMETER ConfigPath
    Ruta opcional a un archivo JSON (ej. studio.config.json) para instalar sin preguntas interactivas.
#>
param(
    [string]$ConfigPath = ""
)

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$TemplateDir = Join-Path $ScriptDir "template"

if (-not (Test-Path $TemplateDir)) {
    throw "No se encontró la carpeta template/ en: $TemplateDir"
}

$Presets = [ordered]@{
    "1" = @{
        Name = "Organic Editorial (Olive + Terracotta + Oat)"
        Primary = "#435F3A"; PrimaryDeep = "#2F4329"; Accent = "#A84F2A"; AccentWarm = "#C96A42"; Panel = "#F5F1EA"; Ink = "#1E241C"
    }
    "2" = @{
        Name = "Editorial Oscuro & Ámbar"
        Primary = "#1F2937"; PrimaryDeep = "#0F172A"; Accent = "#D97706"; AccentWarm = "#F59E0B"; Panel = "#F5F1EA"; Ink = "#111827"
    }
    "3" = @{
        Name = "Tech Cobalto"
        Primary = "#0F172A"; PrimaryDeep = "#020617"; Accent = "#2563EB"; AccentWarm = "#3B82F6"; Panel = "#F1F5F9"; Ink = "#0F172A"
    }
    "4" = @{
        Name = "Minimal Mono"
        Primary = "#18181B"; PrimaryDeep = "#09090B"; Accent = "#52525B"; AccentWarm = "#71717A"; Panel = "#F4F4F5"; Ink = "#18181B"
    }
    "5" = @{
        Name = "Personalizada"
        Primary = "#1F2937"; PrimaryDeep = "#0F172A"; Accent = "#D97706"; AccentWarm = "#F59E0B"; Panel = "#F5F1EA"; Ink = "#111827"
    }
}

function Ask-Value {
    param([string]$Prompt, [string]$Default = "")
    if ($Default -ne "") {
        $val = Read-Host "$Prompt [$Default]"
        if ([string]::IsNullOrWhiteSpace($val)) { return $Default }
        return $val.Trim()
    }
    return (Read-Host "$Prompt").Trim()
}

function Ask-YesNo {
    param([string]$Prompt, [bool]$Default = $true)
    $hint = if ($Default) { "S/n" } else { "s/N" }
    $val = Read-Host "$Prompt [$hint]"
    if ([string]::IsNullOrWhiteSpace($val)) { return $Default }
    return ($val.Trim().ToLower() -match '^(s|si|sí|y|yes)$')
}

function To-Slug {
    param([string]$Text)
    return (($Text.ToLower() -replace '[^a-z0-9]+', '-').Trim('-'))
}

if ($ConfigPath -ne "") {
    if (-not (Test-Path $ConfigPath)) { throw "No existe el archivo de config: $ConfigPath" }
    $cfg = Get-Content $ConfigPath -Raw -Encoding UTF8 | ConvertFrom-Json
} else {
    Write-Host ""
    Write-Host "==============================================================" -ForegroundColor Cyan
    Write-Host "   INSTALADOR INTERACTIVO — VIDEO STUDIO AI KIT" -ForegroundColor Cyan
    Write-Host "   Tu sistema local-first de edición de video y carruseles IA" -ForegroundColor Cyan
    Write-Host "==============================================================" -ForegroundColor Cyan
    Write-Host ""

    Write-Host "1) Identidad de tu estudio / canal" -ForegroundColor Yellow
    $studioName  = Ask-Value "Nombre del estudio" "MiVideoStudio"
    $skillPrefix = (Ask-Value "Prefijo para las skills (ej. vs, vd, vid)" "vs").ToLower() -replace '[^a-z0-9]', ''
    if ([string]::IsNullOrWhiteSpace($skillPrefix)) { $skillPrefix = "vs" }
    $brandName   = Ask-Value "Nombre visible de tu marca/cuenta principal" $studioName
    $brandId     = To-Slug $brandName
    if ([string]::IsNullOrWhiteSpace($brandId)) { $brandId = "default_brand" }
    $handle      = Ask-Value "Handle principal de redes (ej. @mi_canal)" ("@" + ($brandId -replace '-', '_'))
    $niche       = Ask-Value "Nicho o tono visual del canal" "Educativo / Divulgación editorial"

    Write-Host ""
    Write-Host "2) Paleta visual inicial (multi-marca — editable por campaña)" -ForegroundColor Yellow
    foreach ($k in $Presets.Keys) {
        $p = $Presets[$k]
        Write-Host ("   {0}) {1}  (Base: {2}, Acento: {3})" -f $k, $p.Name, $p.Primary, $p.Accent)
    }
    $choice = Ask-Value "Elige un preset de color (1-5)" "1"
    if (-not $Presets.Contains($choice)) { $choice = "1" }
    $chosen = $Presets[$choice]
    $primary     = $chosen.Primary
    $primaryDeep = $chosen.PrimaryDeep
    $accent      = $chosen.Accent
    $accentWarm  = $chosen.AccentWarm
    $panel       = $chosen.Panel
    $ink         = $chosen.Ink
    if ($choice -eq "5") {
        $primary     = Ask-Value "Color base/fondo principal (hex)" $primary
        $primaryDeep = Ask-Value "Color fondo profundo (hex)" $primaryDeep
        $accent      = Ask-Value "Color acento principal (hex)" $accent
        $accentWarm  = Ask-Value "Color acento secundario/cálido (hex)" $accentWarm
        $panel       = Ask-Value "Color panel claro (hex)" $panel
        $ink         = Ask-Value "Color texto oscuro (hex)" $ink
    }
    $forbidden = Ask-Value "Colores a evitar (separados por coma)" "neón estridente, degradados genéricos"

    Write-Host ""
    Write-Host "3) Carpetas destino" -ForegroundColor Yellow
    $defaultStudioDir = Join-Path (Split-Path -Parent $ScriptDir) $studioName
    $studioDir = Ask-Value "Ruta donde instalar tu estudio de video" $defaultStudioDir
    $defaultRuntimeDir = Join-Path $env:USERPROFILE ".videoai-runtime"
    $runtimeDir = Ask-Value "Ruta para runtime pesado (Remotion / voces TTS, fuera de nube)" $defaultRuntimeDir
    $initGit = Ask-YesNo "¿Inicializar repositorio git y .gitignore seguro en esa carpeta?" $true

    $cfg = [PSCustomObject]@{
        studioName  = $studioName
        skillPrefix = $skillPrefix
        brand       = [PSCustomObject]@{
            brand_id         = $brandId
            name             = $brandName
            handle           = $handle
            niche            = $niche
            palette          = [PSCustomObject]@{
                primary     = $primary
                primaryDeep = $primaryDeep
                accent      = $accent
                accentWarm  = $accentWarm
                panel       = $panel
                ink         = $ink
            }
            forbidden_colors = @($forbidden -split ',' | ForEach-Object { $_.Trim() } | Where-Object { $_ -ne '' })
        }
        studioDir   = $studioDir
        runtimeDir  = $runtimeDir
        initGit     = $initGit
    }

    Write-Host ""
    Write-Host "-------------------- RESUMEN --------------------" -ForegroundColor Cyan
    Write-Host "Estudio:      $($cfg.studioName)"
    Write-Host "Skills:       $($cfg.skillPrefix)-studio, $($cfg.skillPrefix)-investigacion, ... (12 skills)"
    Write-Host "Marca base:   $($cfg.brand.name) ($($cfg.brand.handle))"
    Write-Host "Paleta:       Base $($cfg.brand.palette.primary) | Acento $($cfg.brand.palette.accent)"
    Write-Host "Destino:      $($cfg.studioDir)"
    Write-Host "Runtime:      $($cfg.runtimeDir)"
    Write-Host "-------------------------------------------------" -ForegroundColor Cyan
    if (-not (Ask-YesNo "¿Confirmas la instalación con estos datos?" $true)) {
        Write-Host "Instalación cancelada." -ForegroundColor Yellow
        exit 0
    }
}

$studioDir = $cfg.studioDir.TrimEnd('\', '/')
$runtimeDir = $cfg.runtimeDir.TrimEnd('\', '/')
$runtimeDirEscaped = $runtimeDir.Replace('\', '\\')
$skillsDest = Join-Path $studioDir ".agents\skills"

# Create workspace directories
foreach ($sub in @("raw", "audio", "out", "transcript", "xml", "assets", "campaigns\_template", "knowledge", "scripts", "style\brands", ".agents\skills")) {
    New-Item -ItemType Directory -Force -Path (Join-Path $studioDir $sub) | Out-Null
}

$replacements = [ordered]@{
    "{{STUDIO_DIR}}"          = $studioDir
    "{{RUNTIME_DIR_ESCAPED}}" = $runtimeDirEscaped
    "{{RUNTIME_DIR}}"         = $runtimeDir
    "{{DEFAULT_HANDLE}}"      = $cfg.brand.handle
    "{{STUDIO_NAME}}"         = $cfg.studioName
    "{{DEFAULT_BRAND_ID}}"    = $cfg.brand.brand_id
    "{{SKILL_PREFIX}}"        = $cfg.skillPrefix
}

# Copy & personalize non-skill template files
Get-ChildItem $TemplateDir -Recurse -File | Where-Object { $_.FullName -notlike "*\template\skills\*" } | ForEach-Object {
    $rel = $_.FullName.Substring($TemplateDir.Length).TrimStart('\', '/')
    $outPath = Join-Path $studioDir $rel
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $outPath) | Out-Null
    $text = [System.IO.File]::ReadAllText($_.FullName, [System.Text.Encoding]::UTF8)
    foreach ($k in $replacements.Keys) {
        $text = $text.Replace($k, [string]$replacements[$k])
    }
    [System.IO.File]::WriteAllText($outPath, $text, $utf8NoBom)
}

# Copy & personalize skills with chosen prefix
$tplSkills = Join-Path $TemplateDir "skills"
Get-ChildItem $tplSkills -Directory | ForEach-Object {
    $newName = $_.Name -replace '^vs-', ($cfg.skillPrefix + '-')
    $targetSkillDir = Join-Path $skillsDest $newName
    if (Test-Path $targetSkillDir) { Remove-Item -Recurse -Force $targetSkillDir }
    New-Item -ItemType Directory -Force -Path $targetSkillDir | Out-Null
    Get-ChildItem $_.FullName -Recurse -File | ForEach-Object {
        $outPath = Join-Path $targetSkillDir $_.Name
        $text = [System.IO.File]::ReadAllText($_.FullName, [System.Text.Encoding]::UTF8)
        foreach ($k in $replacements.Keys) {
            $text = $text.Replace($k, [string]$replacements[$k])
        }
        [System.IO.File]::WriteAllText($outPath, $text, $utf8NoBom)
    }
}

# Generate user's personalized brand JSON profile compatible with theme.tsx / remotion_render.py
$brandProfile = [PSCustomObject]@{
    brand_id         = $cfg.brand.brand_id
    name             = $cfg.brand.name
    handle           = $cfg.brand.handle
    niche            = $cfg.brand.niche
    palette          = [PSCustomObject]@{
        olive             = $cfg.brand.palette.primary
        oliveMid          = $cfg.brand.palette.primaryDeep
        oliveDeep         = $cfg.brand.palette.primaryDeep
        oliveShadow       = "#090D16"
        terracotta        = $cfg.brand.palette.accent
        terracottaWarm    = $cfg.brand.palette.accentWarm
        terracottaDeep    = $cfg.brand.palette.accent
        oat               = "#E5D5B7"
        oatPanel          = $cfg.brand.palette.panel
        parchment         = "#F8F6F2"
        ink               = $cfg.brand.palette.ink
        inkMuted          = "#4B5563"
        borderOat         = "rgba(229, 213, 183, 0.42)"
        borderOatStrong   = "rgba(229, 213, 183, 0.75)"
        borderOlive       = "rgba(31, 41, 55, 0.24)"
    }
    forbidden_colors = $cfg.brand.forbidden_colors
}
$brandJsonPath = Join-Path $studioDir ("style\brands\" + $cfg.brand.brand_id + ".json")
[System.IO.File]::WriteAllText($brandJsonPath, ($brandProfile | ConvertTo-Json -Depth 6), $utf8NoBom)
[System.IO.File]::WriteAllText((Join-Path $studioDir "studio.config.json"), ($cfg | ConvertTo-Json -Depth 6), $utf8NoBom)

# Copy safe .gitignore
$gitignoreSrc = Join-Path $ScriptDir ".gitignore"
if (Test-Path $gitignoreSrc) {
    Copy-Item -Path $gitignoreSrc -Destination (Join-Path $studioDir ".gitignore") -Force
}

# Optional git init
if ($cfg.initGit -and (Get-Command git -ErrorAction SilentlyContinue)) {
    Push-Location $studioDir
    if (-not (Test-Path ".git")) { git init | Out-Null }
    Pop-Location
}

Write-Host ""
Write-Host "Instalacion completada con exito en: $studioDir" -ForegroundColor Green
Write-Host "Skills instaladas (12): $skillsDest" -ForegroundColor Green
Write-Host "Marca guardada en: $brandJsonPath" -ForegroundColor Green
Write-Host "Siguiente paso: abre esa carpeta en tu agente de IA y usa '$($cfg.skillPrefix)-studio' para iniciar tu primera campaña." -ForegroundColor Cyan
