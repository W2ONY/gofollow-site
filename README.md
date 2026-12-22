# GoFollow

The public help, privacy policy and terms pages of the iOS app GoFollow (够追).

Do not edit the HTML files. They are generated from `content/<lang>.json`:

```sh
python3 build.py          # write every page, then check
python3 build.py --check  # check only; fails if a page is out of date
```

Python 3.9 or later, standard library only. The check covers the shape of the content, tag balance, internal links, leftover markup, and that no page loads anything from another site. External links are not opened.

## Output

- `<lang>/support.html`, `privacy.html`, `terms.html` for each content file. The app links to these.
- `support.html`, `privacy.html`, `terms.html` in the root are the English pages.
- `index.html` opens the help page in the browser's language, or in English.

## Adding a language

1. Copy `content/en.json` to `content/<lang>.json`. The code must be in `LANGUAGES` in `build.py`; the same 30 codes are in the app's `WebLinks.swift`.
2. Translate the values, never the keys. Set `lang`. `app` is `GoFollow`, and 够追 only in `zh-Hans` and `zh-Hant`.
3. Keep the same sections, paragraphs and list items in the same order.
4. Run `python3 build.py`. The language joins the switcher and the redirect by itself.

Markup inside a value:

- `**bold**`
- `[text](key)`: translate the text, keep the key. Keys are listed in `LINKS` in `build.py`.
- `{date}` and `{contact}` stay as they are.
- No HTML and no Markdown beyond this.

Rules for the text:

- Never say real-time or live sales. Data are Apple's daily reports, published the following day.
- "Sales" are the prices customers paid, before tax and commission. Do not translate it as proceeds, profit or income.
- No prices.
- Use the names Apple uses in that language for Issuer ID, Key ID, vendor number, offer codes, Apple Account, Subscriptions, Background App Refresh and Report a Problem.
- Names of buttons and pages in GoFollow must match the app in that language. Used here: Settings, App Store Connect, Disconnect this account, GoFollow Pro, Restore purchases, Manage subscription.
- Arabic is laid out right to left by `build.py`; add no direction marks.

## Before publishing

- Set `UPDATED` in `build.py` to the publication date. It is shared by all languages.
- Read the pages against the app again if it changed: stored data, services contacted, free limits.
- The Simplified Chinese version governs, as on the operator's other sites. Every other language says so in `common.translation_note`.
