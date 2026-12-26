# Download participants with curl, Node.js, Python, PHP or PowerShell

Examples of [`GET /race/:race_id/participants`](https://runsignup.com/API/race/:race_id/participants/GET) for
macOS, Linux and Windows. The Node.js, Python and PHP examples need no extra packages. All of them read credentials from
a file, so that secrets stay out of the command line, your shell history and Git.

## 1. Add your credentials

Copy the sample for the tool you use, then fill in the copy with a text editor. Git ignores the copies.

| | curl, shell and PowerShell | Node.js, Python and PHP |
| --- | --- | --- |
| macOS, Linux | `cp curl.sample.cfg curl.cfg && chmod 600 curl.cfg` | `cp credentials.sample.json credentials.json && chmod 600 credentials.json` |
| Windows | `copy curl.sample.cfg curl.cfg` | `copy credentials.sample.json credentials.json` |

`chmod 600` stops other users of the computer from reading the file. On Windows, keep the folder inside your user folder.

Both pairs of credentials come from the [API Keys page](https://runsignup.com/API/ApiKeys):

- **API key and secret** give access to your races.
- **API caller token and password** say who is calling. They are
  [required from January 1, 2027](https://runsignup.com/API/ChangeLog), as is the `api.runsignup.com` host name. The token
  looks like `<id>.<token>`.

For an API v2 key, `curl.sample.cfg` shows the lines to change. In `credentials.json`, replace `api_key` with
`rsu_api_key`, and move the secret from `params` to `headers` as `X-RSU-API-SECRET`.

## 2. Run it

Replace `123` with a race ID and `456` with an event ID. For several events use a list, such as `"456,789"`.

These get every participant, and save them as `participants.json`:

| | Command | Needs |
| --- | --- | --- |
| Node.js, all systems | `node participants.mjs 123 456` | Node.js 18+ |
| Python, all systems | `python3 participants.py 123 456` (Windows: `py`) | Python 3.8+ |
| PHP, all systems | `php participants.php 123 456` | PHP with the curl extension |
| Shell, macOS and Linux | `sh participants.sh 123 456` | curl, [jq](https://jqlang.org/download/) |
| PowerShell, Windows | `powershell -ExecutionPolicy Bypass -File participants.ps1 123 "456"` | Nothing else on Windows 10 (version 1803) or later |
| PowerShell, macOS and Linux | `pwsh -File participants.ps1 123 "456"` | curl, [PowerShell 7+](https://aka.ms/powershell) |

The API sends participants in pages, currently of up to 2,500. The scripts ask for page 1, 2, 3 and so on until a page is
empty, so they keep working if the limit changes.

For one page as CSV, curl is enough. CSV leaves out some data, such as question responses:

| | |
| --- | --- |
| macOS, Linux | `curl -K curl.cfg -o participants.csv "https://api.runsignup.com/rest/race/123/participants?event_id=456&results_per_page=2500&format=csv"` |
| Windows | `curl.exe -K curl.cfg -o participants.csv "https://api.runsignup.com/rest/race/123/participants?event_id=456&results_per_page=2500&format=csv"` |

### Sending the secret as a header

The API caller password goes in an HTTP header, not in the URL. In PHP with curl:

```php
$url = 'https://api.runsignup.com/rest/race/123/participants?' . http_build_query(array(
	'api_key' => $apiKey,
	'api_secret' => $apiSecret,
	'rsu_api_reg' => $callerToken,
	'event_id' => 456,
	'format' => 'json'
));
$curl = curl_init($url);
curl_setopt($curl, CURLOPT_RETURNTRANSFER, true);
curl_setopt($curl, CURLOPT_HTTPHEADER, array('X-RSU-API-REG-SECRET: ' . $callerPassword));
$response = curl_exec($curl);
```

## 3. Check the result

Errors can arrive with HTTP status 200. The scripts print them. With the single curl command, open the file to check.

| Error | Meaning |
| --- | --- |
| 6, `Key authentication failed` | The API key or secret is wrong, or a legacy key was sent as a v2 key |
| 7, `Permission Denied` | The key has no access to this race. If you have keys for several accounts, try the next one |
| 17, `Invalid API caller credentials` | The caller token or password is wrong |

See the [full list of error codes](https://runsignup.com/API/ErrorCodes).

## Platform differences

- **Windows:** type `curl.exe`. In Windows PowerShell, plain `curl` is an alias for `Invoke-WebRequest`.
- **Windows:** `-ExecutionPolicy Bypass` lets PowerShell run the script. It applies to that one run only.
- **Windows:** save with `-o`, not `>`, because Windows PowerShell re-encodes redirected output.
- **All:** keep the quotes around the URL, because `&` has a special meaning in every shell.
- **Installing curl:** macOS and Windows 10 (version 1803) or later include it. On Linux, use your package manager.
- **Python on macOS:** if you see `CERTIFICATE_VERIFY_FAILED`, run `Install Certificates.command` from the Python folder in
  Applications.
- **PHP:** if `curl_init` is undefined, turn on the curl extension. On Linux, install `php-curl`. On Windows, remove the `;`
  before `extension=curl` in `php.ini`. macOS does not include PHP, so use `brew install php`.

## Good to know

- The API leaves out most optional data without a warning unless you ask for it. The scripts ask for question responses.
  For anything else, add its parameter. The [method's page](https://runsignup.com/API/race/:race_id/participants/GET) lists
  them all.
- `supports_nb=T` says that your code can handle the gender value `X`.
- Legacy keys travel in the URL, so do not share the output of `curl -v`, and keep full URLs out of your logs.
- Do not use these credentials in a web page, where visitors could read them, and keep `credentials.json` out of any folder
  that a web server publishes.
- Downloads contain personal details. Git ignores them here, but store and share them with care.
