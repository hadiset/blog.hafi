# 3D assets

Folder kerja untuk aset 3D situs. Hanya `public/models/` yang ikut ter-deploy.

```
3d/
  scripts/   script bpy (Python Blender) yang membangun scene dan meng-export .glb
  renders/   PNG preview untuk review (tidak ter-deploy)
public/models/   .glb final, disajikan di /models/<nama>.glb
```

## Alur

```sh
blender --background --factory-startup --python 3d/scripts/hero.py
```

Satu script = satu model. Hasilnya `3d/renders/<nama>.png` dan `public/models/<nama>.glb`.
Nama file kebab-case, sama dengan nama script.

## Aturan (menjaga PSI 100)

- **Format:** hanya `.glb` (glTF binary). Bukan `.blend`, `.fbx`, `.obj`.
- **Ukuran:** target ≤ 300 KB per model, maksimal 1 MB. Kompres dulu sebelum commit:
  `npx @gltf-transform/cli optimize in.glb out.glb --compress meshopt --texture-compress webp`.
- **Jangan di jalur LCP.** Model tidak boleh menjadi elemen hero yang menentukan LCP.
  Tampilkan dulu gambar poster (render PNG → WebP), lalu muat viewer 3D lewat
  `import()` hanya saat elemennya terlihat (IntersectionObserver) atau saat diklik.
- **Library viewer** (three.js / `<model-viewer>`) tidak boleh masuk bundle halaman
  secara langsung; selalu dynamic import, agar homepage tetap < 14 KB gzip.
- `prefers-reduced-motion: reduce` → tanpa rotasi otomatis, cukup poster statis.
- Warna material memakai palet Catppuccin dari `docs/design-guide.md`.
