$ErrorActionPreference = 'Continue'
$chrome = 'C:\Program Files\Google\Chrome\Application\chrome.exe'
$base = 'D:\TMS\screenshots'
$fileBase = 'file:///' + ($base -replace '\\', '/')

$pages = [ordered]@{
    landing          = 1000
    login            = 1000
    register         = 1200
    dashboard        = 3200
    create_task      = 2000
    projects         = 1200
    workload         = 1300
    scheduling       = 1300
    notifications    = 1100
    categories       = 1600
    task_detail      = 2800
    add_progress     = 1200
    code_viewer      = 1400
    admin            = 1600
    dashboard_worker = 2800
}

foreach ($name in $pages.Keys) {
    $height = $pages[$name]
    $target = Join-Path $base ($name + '.png')
    & $chrome --headless=new --disable-gpu --hide-scrollbars `
        --allow-file-access-from-files --virtual-time-budget=8000 `
        --screenshot=$target --window-size=1440,$height `
        "$fileBase/html/$name.html" 2>&1 | Out-Null
    if (Test-Path $target) {
        $size = (Get-Item $target).Length
        Write-Output ("{0,-18} {1,8} bytes" -f $name, $size)
    } else {
        Write-Output ("{0,-18} FAILED" -f $name)
    }
}
