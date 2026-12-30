# Install a self-hosted URL shortener on a VPS (Ubuntu, nginx, PHP 8.3)

How to install Short Link on your own server. The commands are for Ubuntu 24.04 with nginx, PHP 8.3 and MariaDB. The [official VPS guide](https://shortlink.abisektamang.com/docs/install-vps) is the reference and also covers Apache.

Replace `go.example.com` with your own address throughout. Point its DNS record at the server first.

## 1. Install the packages

```bash
sudo apt update
sudo apt install nginx mariadb-server unzip \
  php8.3-fpm php8.3-mysql php8.3-mbstring php8.3-curl php8.3-gd php8.3-intl
```

## 2. Copy the files

Unzip the download and copy the contents of its `short-link/` folder to `/var/www/short-link`, then hand the folder to the web server user:

```bash
sudo mkdir -p /var/www/short-link
sudo cp -a short-link/. /var/www/short-link/
sudo chown -R www-data:www-data /var/www/short-link
```

## 3. Create the database

```bash
sudo mariadb
```

```sql
CREATE DATABASE links CHARACTER SET utf8mb4;
CREATE USER 'links'@'localhost' IDENTIFIED BY 'choose-a-long-random-password';
GRANT ALL PRIVILEGES ON links.* TO 'links'@'localhost';
FLUSH PRIVILEGES;
```

The user can reach only this one database, and only from the server itself.

## 4. Configure nginx

The download includes `nginx.conf.example`. Copy it and change three lines:

```bash
sudo cp /var/www/short-link/nginx.conf.example /etc/nginx/sites-available/short-link
sudo nano /etc/nginx/sites-available/short-link
```

| Line | Set it to |
|---|---|
| `server_name` | `go.example.com` |
| `root` | `/var/www/short-link` |
| `fastcgi_pass` | `unix:/run/php/php8.3-fpm.sock` |

Keep the `deny all` lines. They stop visitors from opening configuration and data files.

```bash
sudo ln -s /etc/nginx/sites-available/short-link /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

## 5. Turn on HTTPS

```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d go.example.com
```

Say yes when certbot asks whether to redirect visitors to https.

## 6. Run the installer

Open `https://go.example.com` and follow the four screens described in the [cPanel guide](install-cpanel.md#6-run-the-installer). The database host is `localhost`. Then remove the installer:

```bash
sudo rm -r /var/www/short-link/install
```

## 7. Add the cron job

```bash
sudo crontab -u www-data -e
```

```cron
0 * * * * /usr/bin/php /var/www/short-link/cli/cron.php >/dev/null 2>&1
```

## Optional: larger uploads

For bigger logo and picture uploads, set these in `/etc/php/8.3/fpm/php.ini` and restart PHP:

```ini
upload_max_filesize = 8M
post_max_size = 12M
```

```bash
sudo systemctl restart php8.3-fpm
```

## Before you go live

- Keep the database closed to the internet. MariaDB listens on localhost only by default; leave it that way.
- Allow only the ports you need: `sudo ufw allow OpenSSH && sudo ufw allow 'Nginx Full' && sudo ufw enable`.
- Turn on automatic security updates: `sudo apt install unattended-upgrades`.
- Set up [backups](https://shortlink.abisektamang.com/docs/backup) of the database and the site folder, and test a restore once.

---

[Try the live demo](https://shortlink.abisektamang.com/demo/) · [Get Short Link](https://abisekta.gumroad.com/l/nynvfy)
