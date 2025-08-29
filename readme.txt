# README — Cesel AttachPDF (PyQt5)

**Versión:** 1.0
**Autor:** bmalpartida
**Idioma:** Español

---

## Descripción

Pequeña aplicación GUI (PyQt5) que permite:

* Seleccionar o arrastrar/soltar un **PDF base** (QLineEdit con drag & drop).
* Seleccionar o arrastrar/soltar **archivos para incrustar** (QListWidget con drag & drop).
* Incrustar esos archivos como *attachments* dentro del PDF base (usa **pypdf**).
* Eliminar todos los adjuntos de un PDF (usa **PyMuPDF / fitz**).

El código está organizado en:

* `FileDropLineEditWidget` — QLineEdit con soporte drag\&drop para 1 archivo.
* `FileDropListWidget` — QListWidget con soporte drag\&drop para múltiples archivos y emisión de señal `filesDropped`.
* `EmbedFilesDialog` — diálogo principal que coordina UI y operaciones.

---

## Requisitos (dependencias)

* Python 3.9+ (compatible con 3.7+ en general)
* PyQt5
* pypdf
* PyMuPDF (módulo `fitz`)

Instalación rápida con pip (recomiendo virtualenv/venv):

```bash
python -m venv venv
source venv/bin/activate        # Linux / macOS
venv\Scripts\activate.bat       # Windows

pip install --upgrade pip
pip install PyQt5 pypdf pymupdf
```

> Nota: el paquete PyMuPDF se importa como `import fitz`. En pip se instala `pymupdf`.

---

## Archivos clave

* `cesel_attachpdf_3.py` (o el nombre que elijas): script principal con widgets y lógica.
* `gui_adjuntar.ui`: archivo GUI generado en Qt Designer (incluye widgets promovidos).
* `img/cesel.png` (opcional): ícono mostrado en el diálogo.

---

## Preparar el .ui (Qt Designer) — *PROMOTE TO*

Para que el `.ui` instancie tus clases personalizadas debes **promover** los widgets en Qt Designer:

1. Abrir `gui_adjuntar.ui` en Qt Designer.
2. Seleccionar el `QListWidget` destinado a `listWidget_archivos_seleccionados`.

   * Botón derecho → *Promote to...*
   * `Promoted class name`: `FileDropListWidget`
   * `Header file`: nombre del módulo Python sin `.py`, por ejemplo `cesel_attachpdf_3`
   * Añadir y aceptar.
3. Seleccionar el `QLineEdit` destinado a `lineEdit_cargar_pdf_base`.

   * *Promote to...*
   * `Promoted class name`: `FileDropLineEditWidget`
   * `Header file`: `cesel_attachpdf_3` (o el nombre de tu fichero)
4. Guardar el .ui.

**Importante:** el nombre del *header* debe coincidir exactamente con el nombre del archivo Python que ejecutarás (sin `.py`). Si ejecutas `python cesel_attachpdf_3.py`, usa `cesel_attachpdf_3`.

---

## Ejecución

Ejecuta tu script desde consola (ubicado en el mismo directorio del `.ui` si usas `resource_path`):

```bash
python cesel_attachpdf_3.py
```

Flujo típico de uso:

1. Arrastra y suelta un PDF al campo **Cargar PDF Base** (o usa el botón `Cargar PDF Base`).
2. Arrastra y suelta uno o más archivos al área **Seleccionar Archivos** (o usa `Seleccionar Archivos`).
3. Selecciona carpeta destino (`Ejegir carpeta destino`).
4. Presiona `Incrustar` para generar `NOMBRE_con_adjuntos.pdf` en carpeta destino.
5. Para eliminar adjuntos, usar `Eliminar incrustados` (genera `NOMBRE_sin_adjuntos.pdf`).

---

## Comportamiento y sincronización

* `FileDropListWidget` mantiene un conjunto `selected_files` y **emite** `filesDropped(list)` al cambiar. `EmbedFilesDialog` se conecta a esa señal y sincroniza su `self.selected_files`.
* Si por algún motivo la promoción de widget falla en el `.ui`, el diálogo tiene **fallbacks**: `select_files()` y `execute_embed()` intentan leer directamente los items mostrados en el `listWidget` para no bloquear la operación.
* El `FileDropLineEditWidget` **escribe la ruta** en el `.text()` del QLineEdit; el diálogo lee siempre desde `lineEdit_cargar_pdf_base.text()`.

---

## Solución de problemas comunes

### Mensaje: *"No se seleccionaron archivos para incrustar."*

Causa probable:

* Los archivos se arrastraron sobre la lista y se muestran, pero `EmbedFilesDialog.selected_files` no se actualizó.

Soluciones:

1. Verifica que hayas **promovido** `listWidget_archivos_seleccionados` a `FileDropListWidget` y que el `header`/módulo coincida con el nombre de tu archivo Python. Si no lo promocionaste, la señal `filesDropped` no existirá y la sincronización no ocurrirá.
2. Si no quieres promover, el botón **Seleccionar Archivos** funciona como alternativa — tras seleccionar archivos, la lista será rellenada y el estado interno se sincroniza mediante fallback.

### Error: *"PDF base no encontrado"*

* Asegúrate de que el path mostrado en el QLineEdit sea válido y accesible. Si arrastraste el PDF, confirma que el archivo no esté en una ubicación con permisos de lectura restringidos.
* Evita caracteres especiales/exceso de comillas en el path.

### Problemas con PyMuPDF (fitz)

* Si `import fitz` falla, instala `pymupdf`:

  ```bash
  pip install pymupdf
  ```

### Errores silenciosos al promocionar widgets

* Si Qt Designer no guarda correctamente la promoción o el *header* es incorrecto, el .ui instanciará el widget base (QListWidget/QLineEdit), no tu clase, produciendo falta de señales/metodos. Revisa el `.ui` (XML) para confirmar las entradas en `<customwidgets>`.

---

## Notas de diseño y puntos de refactorización aplicados

* Centralización de la lógica de agregado de archivos con `FileDropListWidget.add_files`.
* Lectura del PDF base siempre desde `lineEdit_cargar_pdf_base.text()` (evita estados duplicados).
* Validaciones y fallbacks para UI no promovida.
* Comentarios en español detallando intención y comportamiento.

Posibles mejoras futuras:

* Añadir logging (archivo `.log`) en vez de depender solo de `QMessageBox`.
* Añadir pruebas unitarias para `embed_files()` y `remove_all_attachments()` con PDFs de prueba.
* Soporte para eliminar/visualizar adjuntos individuales (no solo todos).
* Progreso/feedback (barra de progreso) durante la operación de escritura de PDF.

---

## Empaquetado (opcional)

Para crear un ejecutable con PyInstaller:

```bash
pip install pyinstaller
pyinstaller --onefile --add-data "gui_adjuntar.ui;." --add-data "img/cesel.png;img" cesel_attachpdf_3.py
```

Ajusta `--add-data` según rutas y OS (`:` en macOS/Linux, `;` en Windows dependiendo de versión de PyInstaller).

---

## Licencia

Este proyecto se entrega bajo licencia **MIT** (permite uso, modificación y distribución). Puedes cambiar la licencia si lo deseas.

Contenido del archivo `LICENSE` (sugerido — MIT):

```
MIT License

Copyright (c) 2025 bmalpartida

Permission is hereby granted, free of charge, to any person obtaining a copy
...
```

---

## Changelog (resumen)

* 1.0 — Refactorización y robustecimiento:

  * Widgets drag\&drop con señalización.
  * Sincronización entre lista y diálogo.
  * Comentarios en español ampliados.
  * Fallbacks para UI no promovida.

---

## Contacto / Créditos

Desarrollado por **bmalpartida** (adaptado por ChatGPT según solicitud).
Si necesitas integración extra (logging, tests, empaquetado) o mover funciones a módulos separados, indícalo y lo implemento.

---

¡Listo! Si quieres, te genero también:

* un archivo `requirements.txt`, o
* un pequeño ejemplo de test con `pytest` para validar `embed_files()` y `remove_all_attachments()` con PDFs de muestra. ¿Cuál prefieres primero?
