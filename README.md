# wallpaper-spider

## Commands

### 1. Normal download

```bash
python main.py download
```

Use this for the standard downloader flow. It follows the saved progress state by default and processes pages until it reaches the end or another configured limit.

### 2. Fresh first-pages update mode

```bash
python main.py download --fresh-pages 5
```

Use this when the site has new content and you only want to rescan the first few pages. This mode always starts from the first page, ignores `progress.json`, and stops after the requested number of pages.

### 3. Sync downloaded MP4 files into the local wallpaper library

```bash
python main.py sync-local-library
```

Use this after downloading to sync files from `data/downloads/` into the local wallpaper library. By default it copies into `/home/insua/data/work/soft/live-wallpaper/mp4`. It skips files whose SHA-256 already exists in the target library, overwrites same-name files with different content, and copies brand-new files into the flat target directory.

Both the source and target directories are configurable:

```bash
python main.py sync-local-library --source-root data/downloads --target-root /path/to/library/mp4
```
