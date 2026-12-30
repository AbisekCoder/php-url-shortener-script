# Install a PHP URL shortener on cPanel shared hosting

How to install Short Link on cPanel without shell access. Plan about 15 minutes. The [official cPanel guide](https://shortlink.abisektamang.com/docs/install-cpanel) covers the same steps in more detail.

You need the Short Link download (a zip with a `short-link/` folder) and a hosting account that meets the [requirements](requirements.md).

## 1. Create the address

In cPanel open **Domains** and press **Create A New Domain**. Enter a name such as `go.example.com`, untick **Share document root**, note the **Document Root** and press **Submit**. Older cPanel versions call this **Subdomains**.

## 2. Turn on HTTPS

Open **SSL/TLS Status**, tick your address and press **Run AutoSSL**. When the lock is green, open **Domains** and switch on **Force HTTPS Redirect**. A new domain can need a few hours before the certificate is issued.

## 3. Choose the PHP version

In **MultiPHP Manager**, tick your address, choose PHP 8.3 or newer and press **Apply**. If your host offers **Select PHP Version**, make sure these extensions are ticked: `pdo_mysql`, `mbstring`, `curl`, `gd`, `fileinfo`, `sodium`.

## 4. Upload the files

1. In **File Manager**, open **Settings** and tick **Show Hidden Files (dotfiles)**. The `.htaccess` file is hidden otherwise and would be left behind.
2. In your home folder create a folder named `short-link-files`, upload the zip into it and extract it.
3. Open the extracted `short-link` folder, press **Select All**, then **Move**, and move everything into the folder of your address.

`index.php` and `.htaccess` must sit directly in that folder, not one level deeper.

## 5. Create the database

Open **MySQL Database Wizard**. Create a database, create a user with a generated password, and tick **ALL PRIVILEGES**. Write down the full database name, the user name and the password. cPanel puts your account name in front, for example `myaccount_links`.

## 6. Run the installer

Open your address in a browser, for example `https://go.example.com`. If your host's placeholder page appears, open `https://go.example.com/install/`. Do this right after uploading, so nobody else reaches the installer first.

| Screen | What to do |
|---|---|
| Server | Fix anything marked red. "Short link addresses" must be green. |
| Database | Enter the database name, user and password. Keep host `localhost` and port `3306`. |
| Site and account | Enter the site name, check that the address starts with `https://`, create the admin account (password of at least 10 characters) and enter your license key. |
| Done | Note the cron command that is shown. |

## 7. Delete the install folder

In **File Manager**, delete the `install` folder inside your site folder. You can also delete `short-link-files`.

## 8. Add the cron job

Open **Cron Jobs**, choose **Once Per Hour** under **Common Settings**, and paste the command from the installer. It looks like this:

```text
/usr/local/bin/php /home/myaccount/go.example.com/cli/cron.php >/dev/null 2>&1
```

Your exact command is also in the admin panel under **System**, **Cron job**.

## After installing

- Sign in, open the admin panel and work through [First steps](https://shortlink.abisektamang.com/docs/first-steps).
- Set up [backups](https://shortlink.abisektamang.com/docs/backup) before you invite users.
- Stuck? See [Troubleshooting](https://shortlink.abisektamang.com/docs/troubleshooting) or open a ticket at <https://support.abisektamang.com>.

---

[Try the live demo](https://shortlink.abisektamang.com/demo/) · [Get Short Link](https://abisekta.gumroad.com/l/nynvfy)
