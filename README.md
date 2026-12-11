# Sunda Pasangan

![Sunda Pasangan dalam empat ketebalan · Sunda Pasangan in four weights](images/specimen.png)

![Noto Sans Sundanese dan Sunda Pasangan · Noto Sans Sundanese and Sunda Pasangan](images/pasangan.png)

**[Bahasa Indonesia](#bahasa-indonesia) · [English](#english)**

---

## Bahasa Indonesia

**Sunda Pasangan** adalah font aksara Sunda (Unicode) yang menampilkan **pasangan** sebagai huruf utuh di
kanan-bawah huruf sebelumnya, sesuai *Panduan Baca Tulis Aksara Sunda*. Font ini dikembangkan dari
[Noto Sans Sundanese](https://github.com/notofonts/sundanese) dan tersedia gratis di bawah
[SIL Open Font License 1.1](OFL.txt).

### Unduh

Unduh berkas zip terbaru di halaman **[Releases](../../releases/latest)**. Isinya:

| Berkas | Untuk |
|---|---|
| `SundaPasangan-Regular.ttf`, `-Medium`, `-SemiBold`, `-Bold` | Dipasang di komputer: Word, Pages, desain, dll. |
| `SundaPasanganVariable.ttf` | Satu berkas untuk semua ketebalan (400–700) |
| `OFL.txt` | Lisensi |

Untuk situs web, pakai [`fonts/webfonts/SundaPasanganVariable.woff2`](fonts/webfonts/).

### Cara memasang

- **Mac**: klik dua kali berkas `.ttf`, lalu pilih *Install Font*.
- **Windows**: klik kanan berkas `.ttf`, lalu pilih *Install* (atau *Install for all users*).
- **Linux**: salin berkas `.ttf` ke `~/.local/share/fonts/`, lalu jalankan `fc-cache -f`.

Setelah itu pilih font **Sunda Pasangan** di aplikasi. Mulai ulang aplikasinya bila font belum muncul.

### Mengetik pasangan

Pasangan ditulis dengan tanda **pasangan** U+1BAB (᮫) di antara dua konsonan: ᮊ + ᮫ + ᮞ → ᮊ᮫ᮞ.
Dengan keyboard Keyman
[Complete Standard Sundanese](https://keyman.com/keyboards/sundanese_complete), tekan <kbd>\\</kbd>:
<kbd>r k \\ s</kbd> → ᮛᮊ᮫ᮞ (*raksa*). Keyboard ini sudah menyertakan font Sunda Pasangan.

Tanpa font ini, pasangan biasanya tampil sebagai dua huruf biasa berdampingan dengan tanda ᮫ di antaranya.

### Memakai di situs web

```css
@font-face {
  font-family: 'Sunda Pasangan';
  src: url('/fonts/SundaPasanganVariable.woff2') format('woff2');
  font-weight: 400 700;
  font-display: swap;
  unicode-range: U+1B80-1BBF, U+1CC0-1CC7;
}
body { font-family: 'Sunda Pasangan', sans-serif; }
```

Karena `unicode-range` hanya mencakup aksara Sunda, huruf Latin tetap memakai font berikutnya.

### Membangun dari sumber

Font ini dibuat otomatis dari Noto Sans Sundanese dengan Python dan fontTools. Lihat [`sources/`](sources/).

### Lisensi

Font ini berlisensi [SIL Open Font License 1.1](OFL.txt): boleh dipakai, dibagikan, disematkan di situs
dan aplikasi, serta dimodifikasi, termasuk untuk keperluan komersial. Font ini tidak boleh dijual sebagai
berkas tersendiri, dan font turunannya harus tetap berlisensi OFL.

Copyright 2022 The Noto Project Authors. Modifikasi: Copyright 2026 Mahesa Muhammad Elba.

---

## English

**Sunda Pasangan** is a Unicode font for the Sundanese script (aksara Sunda) that shows **pasangan**
(subjoined consonants) as a full letter at the lower right of the previous letter, as taught in
*Panduan Baca Tulis Aksara Sunda*. It is based on
[Noto Sans Sundanese](https://github.com/notofonts/sundanese) and is free under the
[SIL Open Font License 1.1](OFL.txt).

### Download

Get the latest zip from **[Releases](../../releases/latest)**. It contains:

| File | For |
|---|---|
| `SundaPasangan-Regular.ttf`, `-Medium`, `-SemiBold`, `-Bold` | Installing on your computer: Word, Pages, design apps, etc. |
| `SundaPasanganVariable.ttf` | One file for all weights (400–700) |
| `OFL.txt` | License |

For websites, use [`fonts/webfonts/SundaPasanganVariable.woff2`](fonts/webfonts/).

### Installing

- **Mac**: double-click the `.ttf` file and choose *Install Font*.
- **Windows**: right-click the `.ttf` file and choose *Install*.
- **Linux**: copy the `.ttf` files to `~/.local/share/fonts/` and run `fc-cache -f`.

Then choose **Sunda Pasangan** in your app. Restart the app if the font does not appear.

### Typing pasangan

A pasangan is encoded with the **SUNDANESE SIGN PASANGAN** U+1BAB (᮫) between two consonants:
ᮊ + ᮫ + ᮞ → ᮊ᮫ᮞ. With the Keyman keyboard
[Complete Standard Sundanese](https://keyman.com/keyboards/sundanese_complete), press <kbd>\\</kbd>:
<kbd>r k \\ s</kbd> → ᮛᮊ᮫ᮞ (*raksa*). The keyboard package includes this font.

Without this font, a pasangan usually appears as two ordinary letters side by side with the ᮫ sign between them.

### Using on a website

```css
@font-face {
  font-family: 'Sunda Pasangan';
  src: url('/fonts/SundaPasanganVariable.woff2') format('woff2');
  font-weight: 400 700;
  font-display: swap;
  unicode-range: U+1B80-1BBF, U+1CC0-1CC7;
}
body { font-family: 'Sunda Pasangan', sans-serif; }
```

The `unicode-range` limits the font to Sundanese characters, so Latin text falls back to your next font.

### Building from source

The fonts are generated from Noto Sans Sundanese with Python and fontTools. See [`sources/`](sources/).

### License

This font is licensed under the [SIL Open Font License 1.1](OFL.txt): you may use, share, embed it in
websites and apps, and modify it, including for commercial purposes. It may not be sold as a font file on
its own, and modified versions must remain under the OFL.

Copyright 2022 The Noto Project Authors. Modifications: Copyright 2026 Mahesa Muhammad Elba.
