# Candidate Transformer - PowerShell Run Scripts
# Usage: .\scripts\run.ps1 -Command run

param(
    [Parameter(Mandatory=$false)]
    [ValidateSet("run", "explain", "visualize", "benchmark", "validate", "inspect", "api", "web", "test")]
    [string]$Command = "run",

    [string]$Config = "examples\configs\default.json",
    [string]$Inputs = "examples\sample_inputs",
    [string]$Output = "examples\sample_outputs\default_output.json",
    [string]$Field = "primary_email",
    [string]$InputFile = "ats_candidate.json"
)

$Transform = ".\.venv\Scripts\transform.exe"
$Python = ".\.venv\Scripts\python.exe"

switch ($Command) {
    "run" {
        & $Transform run --inputs $Inputs --config $Config --output $Output
    }
    "explain" {
        & $Transform explain --inputs $Inputs --config $Config --field $Field
    }
    "visualize" {
        & $Transform visualize --inputs $Inputs --config $Config
    }
    "benchmark" {
        & $Transform benchmark --inputs $Inputs --config $Config
    }
    "validate" {
        & $Transform validate --config $Config
    }
    "inspect" {
        & $Transform inspect --input "$Inputs\$InputFile"
    }
    "api" {
        & $Python -m uvicorn candidate_transformer.api.server:app --host 0.0.0.0 --port 8000 --reload
    }
    "web" {
        Set-Location web
        npm run dev
    }
    "test" {
        & $Python -m pytest tests/ -q
    }
}
