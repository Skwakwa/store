# Shoe store on GitHub Pages

A static shoe store that lives entirely in one GitHub repo. No server, no database.
To add shoes, you upload a zip of photos. GitHub does the rest.

## One-time setup (about 10 minutes)

1. Create a new GitHub repository and upload everything in this folder to it (branch `main`).
2. In the repo go to **Settings > Pages** and set **Source** to **GitHub Actions**.
3. Open `config.json` in GitHub (pencil icon) and change:
   - `storeName`, `tagline`, `currency`
   - `whatsapp`: your number with country code, digits only, e.g. `27821234567`
   - `defaultSizes`: sizes shown when you don't list any
4. Wait for the **Actions** tab to show a green tick. Your store is live at
   `https://YOUR-USERNAME.github.io/YOUR-REPO/`

## Adding shoes with a zip

1. In the repo open the **incoming** folder.
2. **Add file > Upload files**, drop in your `.zip`, then **Commit changes**.
3. After 1 to 2 minutes the shoes appear on the site. The zip is deleted automatically.

Try it first with `samples/sample-products.zip`.

### What goes inside the zip

Pick whichever style is easiest. You can mix them in one zip.

| Style | Example | Result |
|---|---|---|
| One photo per shoe | `Air Runner__1899.jpg` | Shoe "Air Runner", price R1899 |
| Extra photos | `Air Runner__1899__2.jpg` | 2nd photo of the same shoe |
| Folder per shoe | `Court Classic__1299/front.jpg`, `side.jpg` | Photos in file name order |
| Details sheet (optional) | `products.csv` | Brand, sizes, description, sale price, sold out |

`products.csv` columns (all optional except `name`):

```
name,price,sale_price,brand,sizes,description,status
Air Runner,1899,1499,Nike,6-11,Lightweight daily trainer.,available
Court Classic,1299,,Adidas,"5,6,7,8",Retro leather court shoe.,sold out
```

- `sizes` accepts a list (`6,7,8`) or a range (`6-11`).
- `status`: `available` or `sold out`.
- Photos are resized and compressed for you (jpg, png and webp all work).

## Changing or removing shoes

- **Update**: upload a new zip with the same shoe name. Price, details and photos are replaced.
- **Mark sold out or change a price**: upload a zip containing only a `products.csv`.
- **Remove a shoe**: open `data/products.json`, delete that shoe's block, commit.
  You can also delete its photos in `images/products/`.
- If a zip can't be read, it is moved to `incoming/failed/` and the Actions run explains why.

## How ordering works

The shopper picks a size and taps **Order on WhatsApp**. A message with the shoe, size,
price and link opens in your WhatsApp. There is no payment or stock counting on the site.

## Good to know

- GitHub's web upload accepts files up to 25 MB. For bigger zips use GitHub Desktop or git (100 MB limit).
- Keep the whole repo under about 1 GB. Photos are shrunk to 1200 px, so this lasts a long time.
- To preview locally: `python -m http.server` in this folder, then open http://localhost:8000.

## Folder map

```
index.html, assets/       the storefront
config.json               store name, WhatsApp number, sizes
data/products.json        the catalog (written by the script)
images/products/          processed photos (written by the script)
incoming/                 drop zips here
scripts/process_zip.py    zip -> products
.github/workflows/site.yml  runs the script, then publishes the site
```
