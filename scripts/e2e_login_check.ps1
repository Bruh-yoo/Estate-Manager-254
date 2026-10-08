$users = @(
  @{ email = 'test_admin@example.com'; password = 'Temporary-Test-Password-123!' }
  @{ email = 'test_finance@example.com'; password = 'Temporary-Test-Password-123!' }
  @{ email = 'test_board@example.com'; password = 'Temporary-Test-Password-123!' }
  @{ email = 'test_security@example.com'; password = 'Temporary-Test-Password-123!' }
  @{ email = 'test_member@example.com'; password = 'Temporary-Test-Password-123!' }
)

foreach ($u in $users) {
  Write-Host "--- LOGIN: $($u.email) ---"
  $session = New-Object Microsoft.PowerShell.Commands.WebRequestSession
  try {
    $body = @{ email = $u.email; password = $u.password } | ConvertTo-Json
    $resp = Invoke-WebRequest -Uri 'http://localhost:8000/api/v1/auth/login' -Method POST -Headers @{'Content-Type'='application/json'} -Body $body -WebSession $session -UseBasicParsing -ErrorAction Stop
    Write-Host "LOGIN_STATUS: $($resp.StatusCode)"
    if ($resp.Headers['Set-Cookie']) { Write-Host "SET_COOKIE_PRESENT: true" }
    else { Write-Host "SET_COOKIE_PRESENT: false" }

    # call /auth/me using the same session (cookies)
    $me = Invoke-WebRequest -Uri 'http://localhost:8000/api/v1/auth/me' -Method GET -WebSession $session -UseBasicParsing -ErrorAction Stop
    Write-Host "ME_STATUS: $($me.StatusCode)"
    Write-Host "ME_BODY: $($me.Content)"
  }
  catch {
    Write-Host "ERROR: $($_.Exception.Message)"
  }
}
