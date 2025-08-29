import os
import sys
from PyQt5 import uic, QtWidgets
from PyQt5.QtWidgets import QDialog, QApplication, QFileDialog, QMessageBox, QListWidget,QLineEdit
from pypdf import PdfReader, PdfWriter
import fitz
from PyQt5.QtCore import Qt, pyqtSignal

def resource_path(relative_path):
    """Obtener ruta absoluta al recurso. Compatible con PyInstaller (_MEIPASS)."""
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

UI_FILE = resource_path("main.ui")

class FileDropLineEditWidget(QLineEdit):
    """
    QLineEdit que acepta hacer drag & drop de UN SOLO archivo.
    Comportamiento:
    - Si se suelta exactamente un archivo válido, se muestra su ruta en el QLineEdit.
    - Si se sueltan varios archivos, no hace nada (ignora la acción).
    Observación: el código principal lee la ruta desde text(), por lo que no
    guardamos un estado adicional que pueda desincronizarse.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)

    def dragEnterEvent(self, event):
        # Aceptar el drag si contiene URLs (archivos)
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dragMoveEvent(self, event):
        # Mantener la aceptación mientras se mueva sobre el widget
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        # Procesar la lista de URLs; solo aceptamos exactamente 1 archivo local
        urls = event.mimeData().urls()
        if not urls:
            return

        # Solo permitir la acción si se arrastra exactamente un archivo
        if len(urls) == 1:
            path = urls[0].toLocalFile()
            if os.path.isfile(path):
                # Mostrar la ruta en el QLineEdit. El resto del programa leerá this.text()
                self.setText(path)  # Mostrar ruta en el QLineEdit
        # Si son varios archivos, no hace nada

# ---------- Widget: QListWidget con drag & drop y señalización ----------
class FileDropListWidget(QListWidget):
    """
    QListWidget especializado con soporte drag & drop para múltiples archivos.
    - Mantiene un conjunto interno `selected_files` para evitar duplicados.
    - Emite la señal `filesDropped(list)` con la lista ordenada cada vez que cambia.
    - Provee método add_files(paths) para agregar desde código (diálogo).
    """
    filesDropped = pyqtSignal(list)
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.selected_files = set()

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        # Itera los URLs y agrega los archivos nuevos al conjunto
        new_files = False
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            if os.path.isfile(path):
                if path not in self.selected_files:
                    self.selected_files.add(path)
                    new_files = True
        if new_files:
            ordered = sorted(self.selected_files)
            self.clear()
            self.addItems(ordered)
            # Emitir señal para que el diálogo principal sincronice su estado
            self.filesDropped.emit(ordered)

# ---------- Diálogo principal ----------
class EmbedFilesDialog(QDialog):
    """
    Diálogo principal que coordina:
    - Selección / arrastre de archivos a incrustar (list widget)
    - Selección / arrastre de PDF base (line edit)
    - Incrustar archivos con pypdf
    - Eliminar adjuntos con PyMuPDF (fitz)
    """
    def __init__(self):
        super().__init__()
        uic.loadUi(UI_FILE, self)
        # Estado: conjunto de rutas seleccionadas para incrustar
        self.selected_files = set()
        # Intentar conectar la señal del list widget promovido para mantener sincronía.
        # Si no promoviste el widget en Qt Designer, la conexión puede fallar y
        # la aplicación seguirá funcionando (con fallback).
        try:
            self.listWidget_archivos_seleccionados.filesDropped.connect(self.update_selected_files)
        except Exception:
            # Si no existe la señal (por ejemplo no promoviste en el UI), lo ignoramos
            pass
        # Conectar otros botones
        self.pushButton_cargar_pdf_base.clicked.connect(self.load_base_pdf)
        self.pushButton_seleccionar_archivos.clicked.connect(self.select_files)
        self.pushButton_clear1.clicked.connect(self.clear1)

        self.pushButton_elegir_Carpeta_destino.clicked.connect(self.choose_output_folder)
        self.pushButton_incrustar.clicked.connect(self.execute_embed)
        self.pushButton_eliminar_incrustados.clicked.connect(self.execute_desincrustar)
        # Hacer QLabel clickeable
        self.label.mousePressEvent = self.show_message
    
    # ----- Sincronización y helpers -----
    def update_selected_files(self, files_list):
        """Recibe una lista ordenada desde FileDropListWidget y la guarda en el estado."""
        self.selected_files = set(files_list)

    def get_base_pdf_path(self):
        """Leer la ruta del PDF base desde el QLineEdit (texto visible)."""
        # El QLineEdit promovido (FileDropLineEditWidget) pone la ruta con setText(path)
        return self.lineEdit_cargar_pdf_base.text().strip()
    
    # ----- Operaciones de UI -----
    def load_base_pdf(self):
        """Abrir el diálogo de archivo para seleccionar el PDF base."""
        # Si ya hay un archivo cargado por drag & drop, usarlo
        if hasattr(self.lineEdit_cargar_pdf_base, "selected_file") and self.lineEdit_cargar_pdf_base.selected_file:
            path = self.lineEdit_cargar_pdf_base.selected_file
            if os.path.isfile(path):
                self.lineEdit_cargar_pdf_base.setText(path)
                return  # Ya no abrimos el diálogo

        # Si no hay archivo por drag & drop, abrir el diálogo
        path, _ = QFileDialog.getOpenFileName(self, "Seleccionar PDF base", "", "PDF Files (*.pdf)")
        if path:
            self.lineEdit_cargar_pdf_base.setText(path)
            if hasattr(self.lineEdit_cargar_pdf_base, "selected_file"):
                self.lineEdit_cargar_pdf_base.selected_file = path

    def select_files(self):
        """
        Abrir el diálogo para seleccionar archivos a incrustar. 
        Usa FileDropListWidget.add_files si el widget fue promovido.
        """
        paths, _ = QFileDialog.getOpenFileNames(self, "Seleccionar archivos a incrustar", "", "All Files (*)")
        if paths:
            # Actualizar estado interno y la vista
            self.selected_files.update(paths)
            # actualizar list widget (si está promovido)
            try:
                self.listWidget_archivos_seleccionados.selected_files.update(paths)
                self.listWidget_archivos_seleccionados.clear()
                self.listWidget_archivos_seleccionados.addItems(sorted(self.listWidget_archivos_seleccionados.selected_files))
            except Exception:
                # Si el list widget no tiene selected_files (no promovido), solo rellenar su vista
                try:
                    self.listWidget_archivos_seleccionados.clear()
                    self.listWidget_archivos_seleccionados.addItems(sorted(self.selected_files))
                except Exception:
                    pass

    def clear1(self):
        """Limpiar la lista de archivos seleccionados (estado y vista)."""
        self.selected_files.clear()
        try:
            # limpiar también el widget promovido si existe
            self.listWidget_archivos_seleccionados.selected_files.clear()
            self.listWidget_archivos_seleccionados.clear()
        except Exception:
            try:
                self.listWidget_archivos_seleccionados.clear()
            except Exception:
                pass

    def choose_output_folder(self):
        """Seleccionar carpeta destino mediante un diálogo."""
        folder = QFileDialog.getExistingDirectory(self, "Seleccionar carpeta destino")
        if folder:
            self.lineEdit_carpeta_destino_elegida.setText(folder)

    # ----- Acciones principales: incrustar / desincrustar -----
    def execute_embed(self):
        """
        Incrusta los archivos seleccionados dentro del PDF base usando pypdf.
        - Lee input_pdf desde el lineedit (o drag&drop)
        - Usa self.selected_files (sincronizado por signal o por fallback)
        """
        # Fallback: si no hay archivos en self.selected_files, intentar leer desde el list widget
        if not self.selected_files:
            try:
                lw = self.listWidget_archivos_seleccionados
                if lw.count() > 0:
                    items = [lw.item(i).text() for i in range(lw.count())]
                    self.selected_files = set(items)
            except Exception:
                pass

        input_pdf = self.get_base_pdf_path()
        output_dir = self.lineEdit_carpeta_destino_elegida.text().strip()

        # Validaciones
        if not os.path.isfile(input_pdf):
            QMessageBox.critical(self, "Error", f"PDF base no encontrado:\n{input_pdf}")
            return
        if not self.selected_files:
            QMessageBox.warning(self, "Atención", "No se seleccionaron archivos para incrustar.")
            return
        if not os.path.isdir(output_dir):
            QMessageBox.critical(self, "Error", f"Carpeta destino no válida:\n{output_dir}")
            return

        # Construir ruta de salida
        base = os.path.splitext(os.path.basename(input_pdf))[0]
        output_pdf = os.path.join(output_dir, f"{base}_con_adjuntos.pdf")
        try:
            self.embed_files(input_pdf, self.selected_files, output_pdf)
        except Exception as e:
            QMessageBox.critical(self, "Error inesperado", str(e))
            return

        # Éxito
        self.lineEdit_indicar_incrustado_ok.setText("¡Listo!")
        QMessageBox.information(self, "Completado", f"PDF generado:\n{output_pdf}")

    def execute_desincrustar(self):
        """
        Elimina todos los adjuntos incrustados del PDF base y guarda una copia limpia.
        Usa PyMuPDF para manipular attachments.
        """
        input_pdf = self.get_base_pdf_path()
        output_dir = self.lineEdit_carpeta_destino_elegida.text().strip()

        # Validaciones
        if not os.path.isfile(input_pdf):
            QMessageBox.critical(self, "Error", f"PDF base no encontrado:\n{input_pdf}")
            return
        if not os.path.isdir(output_dir):
            QMessageBox.critical(self, "Error", f"Carpeta destino no válida:\n{output_dir}")
            return

        # Construir ruta de salida
        base = os.path.splitext(os.path.basename(input_pdf))[0]
        output_pdf = os.path.join(output_dir, f"{base}_sin_adjuntos.pdf")

        try:
            eliminados = self.remove_all_attachments(input_pdf, output_pdf)
        except Exception as e:
            QMessageBox.critical(self, "Error inesperado", str(e))
            return

        # Éxito
        self.lineEdit_indicar_desincrustado_ok.setText("¡Listo!")
        if True:
            QMessageBox.information(
                self,
                "Completado",
                f"Se eliminaron {len(eliminados)} adjuntos:\n" +
                "\n".join(eliminados) +
                f"\n\nPDF generado en:\n{output_pdf}"
            )
        else:
            QMessageBox.information(
                self,
                "Completado",
                f"No se encontraron adjuntos.\nPDF generado en:\n{output_pdf}"
            )
    # ----- Funciones auxiliares estáticas -----
    @staticmethod
    def embed_files(input_pdf_path: str, file_paths: list, output_pdf_path: str):
        """
        Incrusta archivos (file_paths) dentro de input_pdf_path y guarda en output_pdf_path.
        - file_paths puede ser cualquier iterable de rutas.
        - Se preservan páginas y metadata del PDF original.
        """
        reader = PdfReader(input_pdf_path)
        writer = PdfWriter()
        writer.append_pages_from_reader(reader)
        if reader.metadata:
            writer.add_metadata(reader.metadata)
        # Añadir adjuntos (nombre + bytes)
        for path in file_paths:
            name = os.path.basename(path)
            with open(path, "rb") as f:
                data = f.read()
            writer.add_attachment(name, data)
        # Guardar archivo resultante
        with open(output_pdf_path, "wb") as out:
            writer.write(out)
    

    @staticmethod
    def remove_all_attachments(input_path: str, output_path: str):
        """
        Elimina todos los archivos adjuntos de input_path usando PyMuPDF
        y escribe el PDF resultante en output_path.
        Devuelve la lista de nombres de archivos eliminados.
        """
        if not os.path.isfile(input_path):
            raise FileNotFoundError(f"No se encontró el archivo: {input_path}")

        removed_files = []

        with fitz.open(input_path) as doc:
            attachments = doc.embfile_names()
            if attachments:
                for name in attachments:
                    doc.embfile_del(name)
                    removed_files.append(name)
            # Guardar el documento limpió (garbage=4 ayuda a compactar)        
            doc.save(output_path, garbage=4, deflate=True)

        return removed_files
    
    # ----- Mensaje informativo del autor -----
    def show_message(self, event):
        QMessageBox.information(self, "Mensaje", "Desarrollado por bmalpartida -- bryanmalpartida96@gmail.com")

# ---------- Entrada principal ----------
def main():
    app = QApplication(sys.argv)
    dlg = EmbedFilesDialog()
    dlg.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()