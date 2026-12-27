# Download participants with curl, Node.js, Python, PHP or PowerShell

Examples of [`GET /race/:race_id/participants`](https://runsignup.com/API/race/:race_id/participants/GET) for
macOS, Linux and Windows. The Node.js, Python and PHP examples need no extra packages. All of them read credentials from
a file, so that secrets stay out of the command line, your shell history and Git.

## 1. Get your credentials

Both pairs come from the [API Keys page](https://runsignup.com/API/ApiKeys):

- **API key and secret** give access to your races.
- **API caller token and password** say who is calling. They are
  [required from January 1, 2027](https://runsignup.com/API/ChangeLog), as is the `api.runsignup.com` host name. The token
  looks like `<id>.<token>`.

## 2. Run it

Open the instructions for your system. Copy the sample file for the tool you use, fill in the copy with a text editor, then
run one of the commands. Git ignores the copies. Replace `123` with a race ID and `456` with an event ID, or with a list such
as `"456,789"`.

<details>
<summary><b>Windows</b></summary>

Use Command Prompt, and keep the folder inside your user folder so that other users cannot read your credentials.

**PowerShell** comes with Windows, and so does curl since Windows 10 (version 1803), so there is nothing to install.
Fill in `curl.cfg`:

```bat
copy curl.sample.cfg curl.cfg
notepad curl.cfg
```

Save it, then run:

```bat
powershell -ExecutionPolicy Bypass -File participants.ps1 123 "456"
```

`-ExecutionPolicy Bypass` lets PowerShell run the script. It applies to that one run only.

**Node.js 18+, Python 3.8+ or PHP:** fill in `credentials.json`:

```bat
copy credentials.sample.json credentials.json
notepad credentials.json
```

Save it, then run the line for your language:

```bat
node participants.mjs 123 456
py participants.py 123 456
php participants.php 123 456
```

If PHP says that `curl_init` is undefined, remove the `;` before `extension=curl` in `php.ini`.

**One page as CSV, with only curl:**

```bat
curl.exe -K curl.cfg -o participants.csv "https://api.runsignup.com/rest/race/123/participants?event_id=456&results_per_page=2500&format=csv"
```

In PowerShell, type `curl.exe`, because plain `curl` is an alias for `Invoke-WebRequest`. Save with `-o`, not `>`, because
Windows PowerShell re-encodes redirected output.

</details>

<details>
<summary><b>macOS and Linux</b></summary>

`chmod 600` stops other users of the computer from reading your credentials.

**Node.js 18+, Python 3.8+ or PHP:** fill in `credentials.json`:

```sh
cp credentials.sample.json credentials.json
chmod 600 credentials.json
```

Then run the line for your language:

```sh
node participants.mjs 123 456
python3 participants.py 123 456
php participants.php 123 456
```

- **Python on macOS:** if you see `CERTIFICATE_VERIFY_FAILED`, run `Install Certificates.command` from the Python folder in
  Applications.
- **PHP on macOS:** install it with `brew install php`.
- **PHP on Linux:** if `curl_init` is undefined, install `php-curl`.

**Shell or PowerShell:** fill in `curl.cfg`:

```sh
cp curl.sample.cfg curl.cfg
chmod 600 curl.cfg
```

Then run one of these. The first needs curl and [jq](https://jqlang.org/download/), and the second needs curl and
[PowerShell 7+](https://aka.ms/powershell):

```sh
sh participants.sh 123 456
pwsh -File participants.ps1 123 "456"
```

**One page as CSV, with only curl:**

```sh
curl -K curl.cfg -o participants.csv "https://api.runsignup.com/rest/race/123/participants?event_id=456&results_per_page=2500&format=csv"
```

</details>

The scripts get every participant, and save them as `participants.json`. The API sends participants in pages, currently of up
to 2,500. The scripts ask for page 1, 2, 3 and so on until a page is empty, so they keep working if the limit changes.

CSV leaves out some data, such as question responses. In any URL on the command line, keep the quotes, because `&` has a
special meaning in every shell.

**API v2 key:** `curl.sample.cfg` shows the lines to change. In `credentials.json`, replace `api_key` with `rsu_api_key`, and
move the secret from `params` to `headers` as `X-RSU-API-SECRET`.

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

## Good to know

- The API leaves out most optional data without a warning unless you ask for it. The scripts ask for question responses.
  For anything else, add its parameter. The [method's page](https://runsignup.com/API/race/:race_id/participants/GET) lists
  them all.
- `supports_nb=T` says that your code can handle the gender value `X`.
- Legacy keys travel in the URL, so do not share the output of `curl -v`, and keep full URLs out of your logs.
- Do not use these credentials in a web page, where visitors could read them, and keep `credentials.json` out of any folder
  that a web server publishes.
- Downloads contain personal details. Git ignores them here, but store and share them with care.

## Test it

The tests run the commands above against a fake API with made-up participants, so they need no RunSignup account:

| macOS, Linux | Windows |
| --- | --- |
| `python3 tests/test_participants.py` | `py tests\test_participants.py` |

See [tests/README.md](tests/README.md) for more.
