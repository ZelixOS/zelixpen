# ZelixPen

ZelixPen is a lightweight on-screen drawing and annotation tool for ZelixOS. A frameless, transparent overlay lets you mark up the visible desktop; a separate floating toolbar stays available when you switch to pointer mode.

<img src="docs/images/vertical-toolbar.png" alt="ZelixPen 1.2.1 vertical toolbar" align="right" width="124">

## New in 1.2.1

The vertical toolbar opens along the left edge. Drag the grip to move it. Use **−** to hide the palette, page controls and export options, then **+** to restore them.

English, Turkish, and Spanish are available in the toolbar language selector. The selection is saved for the current user.

## New in 1.2

- Annotate with a pen, translucent highlighter, text, geometric shapes, arrows and a temporary laser pointer.
- Choose a whiteboard, chalkboard, grid, ruled paper, dots, coordinates, music staff or a custom image.
- Keep separate undo and redo histories for each page. Erasing preserves the background.
- Save the current page as a PNG or the entire lesson as a PDF. Desktop mode exports annotations only.
- Use `Ctrl+N` to add a page, `Ctrl+S` to save a PNG, `Ctrl+Z` to undo and `Ctrl+Shift+Z` to redo when the toolbar has focus.

## Install

On ZelixOS with ZelixRepo enabled:

```bash
sudo pacman -Syu zelixpen
```

Launch from the application menu or run:

```bash
zelixpen
```

## Quick start

1. Launch ZelixPen. The overlay covers the primary display and the toolbar appears along its left edge.
2. Select **Pen**, **Line**, **Arrow**, **Rectangle**, **Circle**, or **Eraser** and draw with the mouse.
3. Choose a color and adjust the width slider to change subsequent marks.
4. Use **Undo** or **Redo** to revise the drawing. **Clear** asks before removing all marks.
5. Use **+** beside the page counter to add a page. Select **PNG** or **PDF** before exiting to keep your work.
6. Select **Pointer** to use the desktop. Opaque boards hide temporarily. Desktop annotations stay visible. Choose a drawing tool to return to annotation mode.
7. Press `Esc` or the close button to exit.

The toolbar can be dragged to another position. Pointer behavior and window stacking can vary by desktop compositor; the application is designed for ZelixOS desktop sessions, including KDE Plasma.

## Run from source

Install Python, PyQt6 and qt6-svg on an Arch-based desktop, then run:

```bash
git clone https://github.com/ZelixOS/zelixpen.git
cd zelixpen
python main.py
```

The current screen overlay uses the primary display geometry. If you use multiple monitors, test which display is selected by your desktop session before relying on it for a presentation.

## Troubleshooting

- **The overlay does not accept drawing input:** exit pointer mode by selecting a drawing tool; check whether another always-on-top window is covering the toolbar.
- **Clicks do not reach the application below:** switch to Pointer mode. Compositor and desktop behavior can affect input passthrough.
- **PNG export fails:** choose a writable destination and confirm there is sufficient free space.
- **The toolbar is off-screen:** restart the app to restore its default toolbar position.
- **Language is not what you expect:** select a language in the toolbar; the choice is saved for the user.

The package recipe is maintained in [ZelixRepo](https://github.com/ZelixOS/zelix-repo/tree/main/zelixpen). Include the desktop session, display setup, ZelixPen version, and steps to reproduce when reporting a problem.

## ZelixPen 1.2.1 · Sınıfta kullanım

- Kalem, fosforlu kalem, silgi, lazer, metin ve geometrik şekiller sol kenardaki dikey araç çubuğunda. Çubuğu üstteki tutamaçtan sürükleyebilirsiniz.
  Lazer yalnızca dokunurken görünür. Metin eklemek için konuma dokunun.
- Renklerden birine dokunun veya özel bir renk seçin. Kalınlık sürgüsü
  kalem, silgi, fosforlu kalem ve yazı boyutunu etkiler.
- Zemin listesinden beyaz tahta, kara tahta, çizgili, kareli, noktalı,
  koordinat düzlemi veya porte seçin. PNG, JPEG ve WebP görsellerini
  zemin olarak açabilirsiniz. Silgi sadece çizimleri etkiler.
- **İmleç** modunda opak tahtayı geçici olarak gizleyip masaüstünü kullanın.
  Çizim aracına dönünce sayfa geri gelir. Masaüstü zemininde notlar görünür kalır.
- Sayfa sayacının yanındaki **+** yeni sayfa ekler. **‹** ve **›** ile
  sayfa değiştirin. Her sayfanın kendi geri alma geçmişi vardır.
  Temizlenen çizimleri geri alma düğmesiyle kurtarabilirsiniz.
- Sağ üstteki **−** renk, kalınlık, sayfa ve dosya seçeneklerini gizler.
  **+** ile yeniden açın.
- **PNG** yalnızca açık sayfayı, **PDF** bütün sayfaları kaydeder.
  Masaüstü modunda alttaki uygulamalar dosyaya girmez. PNG zemini
  şeffaftır. PDF görüntüleyicileri şeffaf alanı genellikle beyaz gösterir.
  Ders bitmeden kaydedin. Düzenlenebilir sayfalar oturum kapatılınca silinir.

Kısayollar araç çubuğunda odak varken kullanılabilir. Ctrl+N sayfa ekler,
Ctrl+S PNG kaydeder, Ctrl+Z geri alır, Ctrl+Shift+Z yineler ve Esc çıkar.
