"""
Facilitador Legal
-----------------
Fase 1: extracción de datos del Registro Mercantil (PDF digital).
Funciona sin internet. Requiere:  pip install pdfplumber

Al seleccionar el PDF se muestran los datos extraídos en campos EDITABLES.
El usuario puede modificarlos y luego pulsar "Extraer" para generar
"registro_mercantil_extraccion.txt" en la misma carpeta del PDF,
con exactamente lo que esté en pantalla.
"""

import os
import re
import tkinter as tk
from tkinter import filedialog, messagebox

import pdfplumber

NO_ENCONTRADO = "No encontrado"
ARCHIVO_SALIDA = "registro_mercantil_extraccion.txt"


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


def un_solo_renglon(texto):
    """Colapsa saltos de línea y espacios múltiples a un solo espacio,
    respetando los espacios entre letras tal cual vienen del PDF."""
    return " ".join(texto.split())


# ======================================================================
#  REGLAS DE EXTRACCIÓN (Registro Mercantil)
# ======================================================================
def extraer_fecha_inscripcion(texto):
    patron = (
        r"a\s*l\s*o\s*s\s*"
        r"(\d(?:\s*\d)?)\s*"
        r"d\s*[íi]\s*a\s*s\s*"
        r"d\s*e\s*l\s*m\s*e\s*s\s*"
        r"d\s*e\s*"
        r"([a-záéíóúñ]+(?:\s*[a-záéíóúñ]+)*?)\s*"
        r"d\s*e\s*l\s*"
        r"a\s*[ñn]\s*o\s*"
        r"(\d(?:\s*\d){3})"
    )
    m = re.search(patron, texto, re.IGNORECASE)
    if not m:
        return NO_ENCONTRADO
    dia  = re.sub(r"\s+", "", m.group(1))
    mes  = re.sub(r"\s+", "", m.group(2)).lower()
    anio = re.sub(r"\s+", "", m.group(3))
    return f"{dia} de {mes} de {anio}"


def extraer_jurisdiccion(texto):
    patron = (
        r"(C\s*O\s*N\s*"
        r"J\s*U\s*R\s*I\s*S\s*D\s*I\s*C\s*C\s*I\s*[ÓO]\s*N\s*"
        r"Y\s*"
        r"C\s*O\s*M\s*P\s*E\s*T\s*E\s*N\s*C\s*I\s*A\s*"
        r"E\s*N\s*"
        r"L\s*A\s*"
        r"P\s*R\s*O\s*V\s*I\s*N\s*C\s*I\s*A\s*"
        r"D\s*E\s*"
        r"[A-ZÁÉÍÓÚÑ\s]+)"
        r"\s*\.?"
    )
    m = re.search(patron, texto, re.IGNORECASE | re.DOTALL)
    if not m:
        return NO_ENCONTRADO
    # Frase completa en un solo renglón, respetando los espacios tal cual vienen
    return un_solo_renglon(m.group(1))


def extraer_tomo(texto):
    patron = (
        r"T\s*o\s*m\s*o\s*:\s*"
        r"([IVXLCDM](?:\s*[IVXLCDM])*)"
        r"\s*,"
    )
    m = re.search(patron, texto, re.IGNORECASE)
    if not m:
        return NO_ENCONTRADO
    return limpiar(m.group(1))


def extraer_folio(texto):
    patron = (
        r"F\s*o\s*l\s*i\s*o\s*:\s*"
        r"(\d(?:\s*\d)*)"
        r"\s*,"
    )
    m = re.search(patron, texto, re.IGNORECASE)
    if not m:
        return NO_ENCONTRADO
    return limpiar(m.group(1))


def extraer_hoja(texto):
    patron = (
        r"H\s*o\s*j\s*a\s*:\s*"
        r"(\d(?:\s*\d)*)"
        r"\s*,"
    )
    m = re.search(patron, texto, re.IGNORECASE)
    if not m:
        return NO_ENCONTRADO
    return limpiar(m.group(1))


def extraer_libro(texto):
    patron = (
        r"L\s*i\s*b\s*r\s*o\s*:\s*"
        r"([0-9A-Za-zÁÉÍÓÚÑ](?:\s*[0-9A-Za-zÁÉÍÓÚÑ])*)"
        r"\s*,"
    )
    m = re.search(patron, texto, re.IGNORECASE)
    if not m:
        return NO_ENCONTRADO
    return limpiar(m.group(1))


def extraer_registro(ruta_pdf):
    return extraer_desde_texto(leer_pdf(ruta_pdf))


def extraer_desde_texto(texto_crudo):
    texto = limpiar(texto_crudo)
    if not texto:
        raise ValueError(
            "No se pudo leer texto del PDF. Puede ser un PDF escaneado "
            "(requeriría OCR)."
        )
    return {
        "fecha_inscripcion": extraer_fecha_inscripcion(texto),
        "jurisdiccion":      extraer_jurisdiccion(texto),
        "tomo":              extraer_tomo(texto),
        "folio":             extraer_folio(texto),
        "hoja":              extraer_hoja(texto),
        "libro":             extraer_libro(texto),
    }


# ======================================================================
#  Generación del TXT a partir de lo que hay EN PANTALLA
# ======================================================================
def generar_txt_desde_campos(campos_valores, ruta_pdf):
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
#  CAMPOS DE LA INTERFAZ
#  Formato: (clave, etiqueta_visible, alto_de_la_caja, etiqueta_para_txt)
# ======================================================================
CAMPOS_REGISTRO_MERCANTIL = [
    ("fecha_inscripcion", "Fecha de inscripción", 1, "Fecha de inscripción:"),
    ("jurisdiccion",      "Jurisdicción",        2, "Jurisdicción:"),
    ("tomo",              "Tomo",                1, "Tomo:"),
    ("folio",             "Folio",               1, "Folio:"),
    ("hoja",              "Hoja",                1, "Hoja:"),
    ("libro",             "Libro",               1, "Libro:"),
]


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
            text="Registro Mercantil",
            font=("Segoe UI", 11, "bold"),
            bg="#34508c", fg="white",
            activebackground="#4a68a8", activeforeground="white",
            relief="flat", padx=20, pady=8, cursor="hand2",
            command=self.abrir_registro_mercantil,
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

    # ---------- Registro Mercantil ----------
    def abrir_registro_mercantil(self):
        ruta = filedialog.askopenfilename(
            title="Seleccionar documento de Registro Mercantil",
            filetypes=[("Archivos PDF", "*.pdf")],
        )
        if not ruta:
            return
        try:
            datos = extraer_registro(ruta)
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
            self.area, text="Registro Mercantil",
            font=("Segoe UI", 18, "bold"), bg="#f4f6fa", fg="#1f2a44",
        ).pack(anchor="w", padx=30, pady=(10, 2))
        tk.Label(
            self.area,
            text=f"Archivo: {os.path.basename(ruta)}",
            font=("Segoe UI", 9), bg="#f4f6fa", fg="#555555",
            wraplength=820, justify="left",
        ).pack(anchor="w", padx=30, pady=(0, 8))

        # ---------- Botón Extraer FIJO abajo ----------
        marco_boton = tk.Frame(self.area, bg="#f4f6fa")
        marco_boton.pack(side="bottom", fill="x", padx=30, pady=(5, 15))
        tk.Button(
            marco_boton,
            text="Extraer",
            font=("Segoe UI", 12, "bold"),
            bg="#2e7d32", fg="white",
            activebackground="#3e9142", activeforeground="white",
            relief="flat", padx=25, pady=10, cursor="hand2",
            command=self._extraer_datos,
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
        for clave, etiqueta, alto, _ in CAMPOS_REGISTRO_MERCANTIL:
            tk.Label(
                interior, text=etiqueta,
                font=("Segoe UI", 10, "bold"), bg="#f4f6fa", fg="#1f2a44",
            ).pack(anchor="w")
            caja = tk.Text(interior, height=alto, font=("Segoe UI", 10), wrap="word")
            caja.insert("1.0", datos[clave])
            caja.pack(fill="x", pady=(2, 10))
            self._cajas[clave] = caja

    def _extraer_datos(self):
        if not self._ruta_pdf_actual:
            messagebox.showwarning("Aviso", "No hay ningún PDF cargado.")
            return
        try:
            # 1) Guardar el TXT con lo que hay ahora en las cajas
            campos_valores = [
                (etiqueta_txt, self._leer_caja(clave))
                for clave, _, _, etiqueta_txt in CAMPOS_REGISTRO_MERCANTIL
            ]
            ruta_txt = generar_txt_desde_campos(campos_valores, self._ruta_pdf_actual)

            # 2) Volver a extraer del PDF y refrescar las cajas
            datos = extraer_registro(self._ruta_pdf_actual)
            for clave, _, _, _ in CAMPOS_REGISTRO_MERCANTIL:
                caja = self._cajas.get(clave)
                if caja is not None:
                    caja.delete("1.0", "end")
                    caja.insert("1.0", datos[clave])
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo procesar:\n{e}")
            return
        messagebox.showinfo("Listo", f"TXT guardado en:\n{ruta_txt}")

    def _leer_caja(self, clave):
        caja = self._cajas.get(clave)
        if caja is None:
            return ""
        return caja.get("1.0", "end-1c").strip()


if __name__ == "__main__":
    FacilitadorLegal().mainloop()