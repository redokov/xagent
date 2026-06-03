param(
    [string]$SourceFile,
    [string]$OutputFile = "process.puml"
)

if (-not $SourceFile) { Write-Error "No source file"; exit 1 }
if (-not (Test-Path $SourceFile -PathType Leaf)) { Write-Error "File not found: $SourceFile"; exit 1 }

# Читаем файл как строку UTF-8
$prompt = [System.IO.File]::ReadAllText((Resolve-Path $SourceFile).Path, [System.Text.Encoding]::UTF8)
$prompt = [string]$prompt

# Получаем JSON-экранированную строку
$escapedPrompt = ConvertTo-Json $prompt

# Формируем тело запроса
$json = '{"artifact_type":"puml","prompt":' + $escapedPrompt + ',"context":{"style":"eepc"}}'

$tmpFile = [System.IO.Path]::GetTempFileName()
[System.IO.File]::WriteAllText($tmpFile, $json, [System.Text.Encoding]::UTF8)

Write-Host "Sending file (size: $($json.Length) chars)..."

# Отправляем запрос и сохраняем ответ во временный файл ответа
$responseFile = [System.IO.Path]::GetTempFileName()
& curl.exe -s -X POST "http://192.168.0.214:8000/task" `
    -H "Content-Type: application/json" `
    --data-binary "@$tmpFile" `
    -o $responseFile

if ($LASTEXITCODE -ne 0) {
    Write-Error "curl failed with exit code $LASTEXITCODE"
    if (Test-Path $responseFile) {
        Write-Host "Response content (first 500 chars):"
        Get-Content $responseFile -First 500
    }
    Remove-Item $tmpFile, $responseFile -ErrorAction SilentlyContinue
    exit 1
}

# Парсим JSON-ответ
$responseContent = Get-Content $responseFile -Raw -Encoding UTF8
try {
    $responseObj = $responseContent | ConvertFrom-Json
    if ($responseObj.status -eq "ok") {
        # Извлекаем диаграмму из поля content
        $diagram = $responseObj.content
        # Сохраняем в итоговый файл
        [System.IO.File]::WriteAllText((Resolve-Path $OutputFile).Path, $diagram, [System.Text.Encoding]::UTF8)
        Write-Host "Diagram saved to $OutputFile"
    } else {
        Write-Error "Agent returned status: $($responseObj.status)"
        Write-Host "Full response: $responseContent"
    }
} catch {
    Write-Error "Failed to parse JSON response: $_"
    Write-Host "Raw response: $responseContent"
}

# Убираем временные файлы
Remove-Item $tmpFile, $responseFile -ErrorAction SilentlyContinue
