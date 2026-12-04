"""
Facilitador Legal
-----------------
Sección NIT: extracción de datos del documento NIT (PDF digital).
Funciona sin internet. Requiere:  pip install pdfplumber

Al seleccionar el PDF se muestran los datos extraídos en campos EDITABLES.
El usuario puede modificarlos y luego pulsar "Guardar TXT" para generar
"nit_extraccion.txt" en la misma carpeta del PDF, con exactamente
lo que esté en pantalla.
"""

import os
import re
import tkinter as tk
from tkinter import filedialog, messagebox

import pdfplumber

NO_ENCONTRADO = "No encontrado"
ARCHIVO_SALIDA = "nit_extraccion.txt"

DASH = r"[-–—]"


# ======================================================================
#  LECTURA Y LIMPIEZA
# ======================================================================
def leer_pdf(ruta):
    paginas = []
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            paginas.append(pagina.extract_text() or "")
    return "\n".join(paginas)


def limpiar(texto):
    return " ".join(texto.split()).strip()


def buscar(patron, texto, flags=re.IGNORECASE):
    m = re.search(patron, texto, flags)
    if not m:
        return NO_ENCONTRADO
    valor = limpiar(m.group(1))
    return valor if valor else NO_ENCONTRADO


# ======================================================================
#  REGLAS DE EXTRACCIÓN (documento NIT)
# ======================================================================
def extraer_nit(texto):
    """NIT: 50004356087"""
    return buscar(r"\bNIT\s*:\s*([0-9]+)", texto)


def extraer_titular(texto):
    """Nombre: Cordón & Breijo S.R.L."""
    return buscar(
        r"\bNombre\s*:\s*(.+?)"
        r"(?=\s*(?:Fecha\s+de\s+inscripci[óo]n\s+fiscal\s*:|\d{2,6}\s*-\s*\d{2,6}\s*-|$))",
        texto,
    )


def extraer_fecha_inscripcion(texto):
    """Fecha de inscripción fiscal: 09/05/2023"""
    return buscar(
        r"Fecha\s+de\s+inscripci[óo]n\s+fiscal\s*:\s*([0-9]{2}/[0-9]{2}/[0-9]{4})",
        texto,
    )


def extraer_folio(texto):
    """Folio: 39611"""
    return buscar(r"\bFolio\s*:\s*([0-9]+)", texto)


def extraer_codigo_barras(texto):
    """9065 - 7800 - 5340 - 8012"""
    return buscar(
        r"(\d{2,6}(?:\s*-\s*\d{2,6}){2,})",
        texto,
    )


def extraer_nit_desde_pdf(ruta_pdf):
    return extraer_desde_texto(leer_pdf(ruta_pdf))


def extraer_desde_texto(texto_crudo):
    texto = limpiar(texto_crudo)
    if not texto:
        raise ValueError(
            "No se pudo leer texto del PDF. Puede ser un PDF escaneado "
            "(requeriría OCR)."
        )
    return {
        "nit": extraer_nit(texto),
        "titular": extraer_titular(texto),
        "fecha_inscripcion": extraer_fecha_inscripcion(texto),
        "folio": extraer_folio(texto),
        "codigo_barras": extraer_codigo_barras(texto),
    }


# ======================================================================
#  Generación del TXT a partir de lo que hay EN PANTALLA
# ======================================================================
def generar_txt_desde_campos(campos_valores, ruta_pdf):
    """
    campos_valores: lista de tuplas (etiqueta_para_txt, valor_actual_en_caja)
    Escribe exactamente el valor que esté en cada caja (editado o no).
    """
    carpeta = os.path.dirname(os.path.abspath(ruta_pdf))
    ruta_txt = os.path.join(carpeta, ARCHIVO_SALIDA)

    lineas = []
    for etiqueta, valor in campos_valores:
        lineas.append(etiqueta)
        lineas.append(valor)
        lineas.append("")

    with open(ruta_txt, "w", encoding="utf-8-sig") as f:
        f.write("\n".join(lineas))
    return ruta_txt


# ======================================================================
#  INTERFAZ
# ======================================================================
class FacilitadorLegal(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Facilitador Legal")
        self.geometry("900x700")
        self.minsize(700, 450)
        self._ruta_pdf_actual = None
        self._cajas = {}
        self._crear_menu_superior()
        self._crear_area_principal()

    def _crear_menu_superior(self):
        barra = tk.Frame(self, bg="#1f2a44", height=50)
        barra.pack(side="top", fill="x")
        tk.Button(
            barra,
            text="NIT",
            font=("Segoe UI", 11, "bold"),
            bg="#34508c", fg="white",
            activebackground="#4a68a8", activeforeground="white",
            relief="flat", padx=20, pady=8, cursor="hand2",
            command=self.abrir_nit,
        ).pack(side="left", padx=10, pady=8)

    def _crear_area_principal(self):
        self.area = tk.Frame(self, bg="#f4f6fa")
        self.area.pack(fill="both", expand=True)
        self._pantalla_inicio()

    def _limpiar_area(self):
        try:
            self.unbind_all("<MouseWheel>")
            self.unbind_all("<Button-4>")
            self.unbind_all("<Button-5>")
        except Exception:
            pass
        for w in self.area.winfo_children():
            w.destroy()
        self._cajas = {}

    def _pantalla_inicio(self):
        self._limpiar_area()
        self._ruta_pdf_actual = None
        tk.Label(
            self.area, text="Facilitador Legal",
            font=("Segoe UI", 24, "bold"), bg="#f4f6fa", fg="#1f2a44",
        ).pack(pady=(60, 10))
        tk.Label(
            self.area,
            text="Selecciona una opción del menú superior para comenzar.",
            font=("Segoe UI", 12), bg="#f4f6fa", fg="#555555",
        ).pack()

    # ---------- Sección NIT ----------
    def abrir_nit(self):
        ruta = filedialog.askopenfilename(
            title="Seleccionar documento NIT",
            filetypes=[("Archivos PDF", "*.pdf")],
        )
        if not ruta:
            return
        try:
            datos = extraer_nit_desde_pdf(ruta)
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo procesar el documento:\n{e}")
            return
        self._ruta_pdf_actual = ruta
        self._mostrar_resultado(ruta, datos)

    def _mostrar_resultado(self, ruta, datos):
        self._limpiar_area()

        # ---------- Barra superior fija (Volver) ----------
        barra = tk.Frame(self.area, bg="#f4f6fa")
        barra.pack(fill="x", padx=30, pady=(15, 0))
        tk.Button(
            barra, text="← Volver",
            font=("Segoe UI", 10, "bold"),
            bg="#e0e4ec", fg="#1f2a44",
            activebackground="#cdd3e0", relief="flat",
            padx=12, pady=4, cursor="hand2",
            command=self._pantalla_inicio,
        ).pack(side="left")

        tk.Label(
            self.area, text="NIT",
            font=("Segoe UI", 18, "bold"), bg="#f4f6fa", fg="#1f2a44",
        ).pack(anchor="w", padx=30, pady=(10, 2))
        tk.Label(
            self.area,
            text=f"Archivo: {os.path.basename(ruta)}",
            font=("Segoe UI", 9), bg="#f4f6fa", fg="#555555",
            wraplength=820, justify="left",
        ).pack(anchor="w", padx=30, pady=(0, 8))

        # ---------- Botón Guardar TXT FIJO abajo ----------
        marco_boton = tk.Frame(self.area, bg="#f4f6fa")
        marco_boton.pack(side="bottom", fill="x", padx=30, pady=(5, 15))
        tk.Button(
            marco_boton,
            text="Guardar TXT",
            font=("Segoe UI", 12, "bold"),
            bg="#2e7d32", fg="white",
            activebackground="#3e9142", activeforeground="white",
            relief="flat", padx=25, pady=10, cursor="hand2",
            command=self._guardar_txt,
        ).pack(side="right")

        # ---------- Área con scroll para los campos ----------
        contenedor = tk.Frame(self.area, bg="#f4f6fa")
        contenedor.pack(fill="both", expand=True, padx=30, pady=(0, 5))

        canvas = tk.Canvas(contenedor, bg="#f4f6fa", highlightthickness=0)
        scrollbar = tk.Scrollbar(contenedor, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        interior = tk.Frame(canvas, bg="#f4f6fa")
        ventana_id = canvas.create_window((0, 0), window=interior, anchor="nw")

        def _ajustar_ancho(event):
            canvas.itemconfig(ventana_id, width=event.width)

        def _ajustar_scrollregion(event):
            canvas.configure(scrollregion=canvas.bbox("all"))

        canvas.bind("<Configure>", _ajustar_ancho)
        interior.bind("<Configure>", _ajustar_scrollregion)

        def _rueda(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        canvas.bind_all("<MouseWheel>", _rueda)
        canvas.bind_all("<Button-4>", lambda e: canvas.yview_scroll(-1, "units"))
        canvas.bind_all("<Button-5>", lambda e: canvas.yview_scroll(1, "units"))

        # ---------- Campos editables dentro del scroll ----------
        campos = [
            ("nit",              "NIT", 1),
            ("titular",          "Titular", 2),
            ("fecha_inscripcion","Fecha de inscripción fiscal", 1),
            ("folio",            "Folio", 1),
            ("codigo_barras",    "Número del código de barras", 2),
        ]
        for clave, etiqueta, alto in campos:
            tk.Label(
                interior, text=etiqueta,
                font=("Segoe UI", 10, "bold"), bg="#f4f6fa", fg="#1f2a44",
            ).pack(anchor="w")
            caja = tk.Text(interior, height=alto, font=("Segoe UI", 10), wrap="word")
            caja.insert("1.0", datos[clave])
            caja.pack(fill="x", pady=(2, 10))
            self._cajas[clave] = caja

    def _guardar_txt(self):
        if not self._ruta_pdf_actual:
            messagebox.showwarning("Aviso", "No hay ningún PDF cargado.")
            return
        try:
            campos_valores = [
                ("NIT:", self._leer_caja("nit")),
                ("Titular:", self._leer_caja("titular")),
                ("Fecha de inscripción fiscal:", self._leer_caja("fecha_inscripcion")),
                ("Folio:", self._leer_caja("folio")),
                ("Número del código de barras:", self._leer_caja("codigo_barras")),
            ]
            ruta_txt = generar_txt_desde_campos(campos_valores, self._ruta_pdf_actual)
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo guardar el TXT:\n{e}")
            return
        messagebox.showinfo("Listo", f"TXT guardado en:\n{ruta_txt}")

    def _leer_caja(self, clave):
        caja = self._cajas.get(clave)
        if caja is None:
            return ""
        return caja.get("1.0", "end-1c").strip()


if __name__ == "__main__":
    FacilitadorLegal().mainloop()