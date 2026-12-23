# 🎬 Localised Soundtrack ( Prosperity Music - By Prajwal )

An open-source, community-driven database mapping official multi-language dubbed song versions and curated artwork for Indian films (**202 movies**, 1948–2026) across **Hindi, Telugu, Tamil, Kannada, and Malayalam** on **JioSaavn** and **YouTube Music**.

---

## 🌟 Why this exists?
Multi-language Indian movies (like *RRR, Pushpa, K.G.F, Salaar, Kalki 2898 AD, Baahubali, Coolie, Sita Ramam*) release their soundtracks across multiple regional languages.
However, song titles, playback singers, durations, and album track order differ completely across dubs:
- *Hindi:* **Sholay**
- *Telugu:* **Etthara Jenda**
- *Tamil:* **Koole**
- *Kannada:* **Etthuva Jenda**
- *Malayalam:* **Etthuka Jenda**

This repository provides pre-verified, high-precision mapping (`jiosaavn` IDs, `yt_id`s, and TV/Phone artwork overrides) so any music streaming app can fetch localised soundtrack versions instantly in **< 5ms** without heavy API searches or audio processing.

---

## ⚡ CDN Usage (Unlimited & Zero Rate Limit)
Fetch the full bundled database or any individual movie mapping via **jsDelivr CDN**:

```http
GET https://cdn.jsdelivr.net/gh/prosperity-music/localised-soundtrack@main/db.min.json
GET https://cdn.jsdelivr.net/gh/prosperity-music/localised-soundtrack@main/movies/{movie_slug}.json
```

Example for RRR:
`https://cdn.jsdelivr.net/gh/prosperity-music/localised-soundtrack@main/movies/rrr.json`

---

## 📁 Repository Structure
```text
localised-soundtrack/
  ├── db.min.json               # Minified bundle of all 202 movies
  ├── schema.json               # JSON Schema definition (tracks + artwork)
  ├── README.md                 # Documentation & Contribution Guide
  ├── scripts/
  │     └── build_bundle.py   # Bundle builder script
  └── movies/                   # Individual movie mappings (one JSON per movie)
        ├── rrr.json
        ├── pushpa_2.json
        ├── sita_ramam.json
        ├── coolie.json
        └── ...
```

---

## 🎨 Artwork Support (TV & Phone)
Each movie (and optionally individual songs or language versions) supports curated TMDB artwork overrides:
- **Movie-level `artwork`**:
  - `tv_wide_url` + `tv_position` (`"left" | "center" | "right"`)
  - `tv_wide_by_lang`: per-language `{ url, position }` overrides
  - `phone_cover_url`: default portrait/square cover
  - `phone_covers_by_lang`: per-language phone cover URLs
- **Song-level overrides**: `tv_wide_url`, `tv_position`
- **Version-level overrides**: `versions.<lang>.cover_url`

### 🖼️ Artwork Showcase (TV Wide + Phone Cover)
| Movie | TV Wide (`16:9`) | Phone Cover (`2:3`) |
|---|---|---|
| **RRR (2022)** | <img src="assets/previews/rrr_wide.jpg" width="320" alt="RRR TV Wide" /> | <img src="assets/previews/rrr_cover.jpg" width="120" alt="RRR Phone Cover" /> |
| **Kalki 2898 AD (2024)** | <img src="assets/previews/kalki_wide.jpg" width="320" alt="Kalki 2898 AD TV Wide" /> | <img src="assets/previews/kalki_cover.jpg" width="120" alt="Kalki 2898 AD Phone Cover" /> |
| **Coolie (2025)** | <img src="assets/previews/coolie_wide.jpg" width="320" alt="Coolie TV Wide" /> | <img src="assets/previews/coolie_cover.jpg" width="120" alt="Coolie Phone Cover" /> |
| **Sita Ramam (2022)** | <img src="assets/previews/sita_wide.jpg" width="320" alt="Sita Ramam TV Wide" /> | <img src="assets/previews/sita_cover.jpg" width="120" alt="Sita Ramam Phone Cover" /> |

### 🌐 Loading TMDB Artwork Without VPN (DNS-over-HTTPS)
Some regional ISPs block `image.tmdb.org` at the **ISP DNS** level. Instead of mirroring gigabytes of images or requiring a VPN, client apps can resolve TMDB directly inside **OkHttp / Coil** using **DNS-over-HTTPS (DoH)** (Cloudflare `1.1.1.1` or Google `8.8.8.8`):

```kotlin
// build.gradle.kts: implementation("com.squareup.okhttp3:okhttp-dnsoverhttps:4.12.0")
val bootstrapClient = OkHttpClient()
val dohDns = DnsOverHttps.Builder()
    .client(bootstrapClient)
    .url("https://1.1.1.1/dns-query".toHttpUrl())
    .bootstrapDnsHosts(InetAddress.getByName("1.1.1.1"), InetAddress.getByName("1.0.0.1"))
    .build()

val imageClient = bootstrapClient.newBuilder().dns(dohDns).build()
```

This keeps the repository lightweight while ensuring TMDB artwork loads reliably without a VPN on DNS-blocked networks.

---

## 🧠 How App Generates Movie Slugs (`movie_slug.json`)

The app computes file names deterministically from movie/album titles using the following normalization (`toMovieSlug`):

1. **Extract Parent Movie from Singles**: If a title or album contains `(From "Movie Name")` or `From "..."`, extract the parent movie name so early singles map directly to the movie JSON.
2. **Remove HTML entities**: `&quot;` -> `"`, `&amp;` -> `&`, `&#039;` -> `'`
3. **Strip Language Qualifiers**: e.g., `(Telugu)`, `(Tamil)`, `[Hindi]`, `(Original Soundtrack)`, `[Malayalam]`
4. **Strip Music Album Buzzwords**: `Original Motion Picture Soundtrack`, `OST`, `Single`, `Album`, `Audio`, `Video`, `BGM`, `Full Song`
5. **Normalize Dots in Acronyms**: `R.R.R.` -> `RRR`, `K.G.F.` -> `KGF`
6. **Normalize Parts & Chapters**: `Part 1` -> `part_1`, `Chapter 2` -> `chapter_2`
7. **Replace Special Characters with Underscore**: Convert non-alphanumeric characters to `_`, collapse multiple `_`, and trim leading/trailing underscores.
8. **Lowercased string**: All slugs are 100% lowercase.

---

## 📋 Standard Movie JSON Template

```json
{
  "movie": "Coolie",
  "movie_slug": "coolie",
  "year": 2025,
  "music_director": "Anirudh Ravichander",
  "languages": [
    "hindi",
    "tamil",
    "telugu",
    "kannada",
    "malayalam"
  ],
  "artwork": {
    "tv_wide_url": "https://image.tmdb.org/t/p/original/...",
    "tv_position": "center",
    "phone_cover_url": "https://image.tmdb.org/t/p/original/..."
  },
  "songs": [
    {
      "slug": "powerhouse",
      "canonical_title": "Powerhouse",
      "approx_duration_sec": 240,
      "versions": {
        "hindi": {
          "title": "Powerhouse (Hindi)",
          "id": "JIOSAAVN_ID_HERE",
          "duration_sec": 240,
          "singers": "Singer Name",
          "album": "Coolie (Hindi)",
          "yt_id": "YOUTUBE_VIDEO_ID"
        }
      }
    }
  ]
}
```

### Key Field Descriptions:
- **`movie`**: Clean movie name with proper capitalization.
- **`movie_slug`**: File name without `.json`.
- **`music_director`**: Primary composer name.
- **`languages`**: Array of regional languages available (`hindi`, `tamil`, `telugu`, `kannada`, `malayalam`).
- **`artwork`**: Optional TV wide backdrop and Phone cover overrides.
- **`songs[].versions.<lang>.id`**: Raw JioSaavn track ID.
- **`songs[].versions.<lang>.yt_id`**: Optional YouTube Music video ID.
- **`songs[].versions.<lang>.cover_url`**: Optional per-version cover override.

---

## 🤝 How to Contribute a New Movie
1. Fork this repository.
2. Create `movies/<movie_slug>.json` following `schema.json`.
3. Rebuild `db.min.json` (`python scripts/build_bundle.py`).
4. Submit a Pull Request! 🎉
