"""
Facilitador Legal
-----------------
Fase 1: extracción de datos de la Escritura Pública (PDF digital).
Funciona sin internet. Requiere:  pip install pdfplumber

Al seleccionar el PDF se muestran los datos extraídos en campos EDITABLES.
El usuario puede modificarlos y luego pulsar "Guardar TXT" para generar
"escritura_extraccion.txt" en la misma carpeta del PDF, con exactamente
lo que esté en pantalla.
"""

import os
import re
import tkinter as tk
from tkinter import filedialog, messagebox

import pdfplumber

NO_ENCONTRADO = "No encontrado"
ARCHIVO_SALIDA = "escritura_extraccion.txt"

DASH = r"[-–—]"
FIN = r"(?=\s*" + DASH + r"{2,})"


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


def normalizar_comillas(texto):
    return re.sub(r"[“”„‟«»¨´`‘’'\"]", '"', texto)


def buscar(patron, texto, flags=re.IGNORECASE):
    m = re.search(patron, texto, flags)
    if not m:
        return NO_ENCONTRADO
    valor = limpiar(m.group(1))
    return valor if valor else NO_ENCONTRADO


def primero_encontrado(*valores):
    for v in valores:
        if v != NO_ENCONTRADO:
            return v
    return NO_ENCONTRADO


# ======================================================================
#  REGLAS DE EXTRACCIÓN
# ======================================================================
def extraer_nombre(texto):
    valor = buscar(
        r"ESCRITURA\s+P[ÚU]BLICA\s+DE\s+CONSTITUCI[ÓO]N\s+DE\s+(.+?)" + FIN,
        texto,
    )
    if valor == NO_ENCONTRADO:
        return valor
    valor = normalizar_comillas(valor)
    valor = re.sub(r'(?<=")\s*\.\s*$', "", valor)
    return valor.strip()


def extraer_numero(texto):
    return buscar(r"N[ÚU]MERO\s*:\s*[-–—\s]*([^.\-–—]+)", texto)


def extraer_fecha(texto):
    return buscar(
        r"\bEn\s+[^.]{1,200}?,\s*a\s+los\s+(.+?)(?=\s*(?:\.|" + DASH + r"{2,}))",
        texto,
    )


def extraer_notario(texto):
    con_ante = buscar(r"ANTE\s+M[IÍ]\s*:\s*[-–—\s]*(.+?)" + FIN, texto)
    sin_ante = buscar(r"(LICENCIAD[AO]\s.+?)" + FIN, texto, flags=0)
    return primero_encontrado(con_ante, sin_ante)


def extraer_representante(texto):
    return buscar(
        r"(?:DECISI[ÓO]N|ACUERDO)\s+N[ÚU]MERO\s+1\s*:\s*Designar\s+"
        r"(?:como\s+\S+\s+)?a\s+(.+?)" + FIN,
        texto,
    )


def extraer_domicilio(texto):
    estatutos = buscar(r"(El\s+domicilio\s+Social\s+se\s+establece\s.+?)" + FIN, texto)
    clausula = buscar(
        r"(La\s+sociedad\s+[^.:;]{0,60}?domicilio\s+en\s+[^.;]+\.)", texto
    )
    return primero_encontrado(estatutos, clausula)


def extraer_objeto(texto):
    m = re.search(r"TERCERA\s*:", texto, re.IGNORECASE)
    if not m:
        return NO_ENCONTRADO
    resto = texto[m.end():]
    ini = re.search(
        r"(?:La\s+sociedad\s+)?tiene\s+(?:por|como)\s+objeto", resto, re.IGNORECASE
    )
    if not ini:
        return NO_ENCONTRADO
    resto = resto[ini.start():]
    fin = re.search(
        r"(?:\by\s+)?\btendr[áa]\s+(?:su\s+)?(?:una\s+duraci[óo]n|domicilio)",
        resto, re.IGNORECASE,
    )
    if not fin:
        fin = re.search(DASH + r"{2,}", resto)
    if not fin:
        return NO_ENCONTRADO
    resto = resto[:fin.start()]
    resto = re.sub(DASH + r"{2,}", " ", resto)
    resto = limpiar(resto).rstrip(" -–—")
    return resto if resto else NO_ENCONTRADO


def extraer_escritura(ruta_pdf):
    return extraer_desde_texto(leer_pdf(ruta_pdf))


def extraer_desde_texto(texto_crudo):
    texto = limpiar(texto_crudo)
    if not texto:
        raise ValueError(
            "No se pudo leer texto del PDF. Puede ser un PDF escaneado "
            "(requeriría OCR)."
        )
    return {
        "nombre": extraer_nombre(texto),
        "numero": extraer_numero(texto),
        "fecha": extraer_fecha(texto),
        "notario": extraer_notario(texto),
        "representante": extraer_representante(texto),
        "domicilio": extraer_domicilio(texto),
        "objeto": extraer_objeto(texto),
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
        self.geometry("900x700")       # ventana un poco más baja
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
            text="Escritura Pública",
            font=("Segoe UI", 11, "bold"),
            bg="#34508c", fg="white",
            activebackground="#4a68a8", activeforeground="white",
            relief="flat", padx=20, pady=8, cursor="hand2",
            command=self.abrir_escritura_publica,
        ).pack(side="left", padx=10, pady=8)

    def _crear_area_principal(self):
        self.area = tk.Frame(self, bg="#f4f6fa")
        self.area.pack(fill="both", expand=True)
        self._pantalla_inicio()

    def _limpiar_area(self):
        # Quitar binds globales de la rueda antes de destruir widgets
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

    # ---------- Fase 1: Escritura Pública ----------
    def abrir_escritura_publica(self):
        ruta = filedialog.askopenfilename(
            title="Seleccionar Escritura Pública",
            filetypes=[("Archivos PDF", "*.pdf")],
        )
        if not ruta:
            return
        try:
            datos = extraer_escritura(ruta)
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
            self.area, text="Escritura Pública",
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

        # Rueda del ratón (Windows / Linux)
        def _rueda(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        canvas.bind_all("<MouseWheel>", _rueda)
        canvas.bind_all("<Button-4>", lambda e: canvas.yview_scroll(-1, "units"))
        canvas.bind_all("<Button-5>", lambda e: canvas.yview_scroll(1, "units"))

        # ---------- Campos editables dentro del scroll ----------
        campos = [
            ("nombre",        "Nombre y denominación", 2),
            ("numero",        "Número de escritura notarial", 1),
            ("fecha",         "Fecha de emisión", 1),
            ("notario",       "Notario que autoriza, su competencia y sede notarial", 3),
            ("representante", "Quién representa", 3),
            ("domicilio",     "Domicilio social", 3),
            ("objeto",        "Objeto", 5),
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
            # Se lee el contenido ACTUAL de cada caja
            campos_valores = [
                ("Nombre y denominación:", self._leer_caja("nombre")),
                ("Número de escritura notarial y fecha de emisión:",
                 f"Número: {self._leer_caja('numero')}\nFecha: {self._leer_caja('fecha')}"),
                ("Notario que autoriza, su competencia y sede notarial:",
                 self._leer_caja("notario")),
                ("Quién representa:", self._leer_caja("representante")),
                ("Domicilio social:", self._leer_caja("domicilio")),
                ("Objeto:", self._leer_caja("objeto")),
            ]
            ruta_txt = generar_txt_desde_campos(campos_valores, self._ruta_pdf_actual)
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo guardar el TXT:\n{e}")
            return
        messagebox.showinfo("Listo", f"TXT guardado en:\n{ruta_txt}")

    def _leer_caja(self, clave):
        """Devuelve el texto actual de la caja (sin el salto final)."""
        caja = self._cajas.get(clave)
        if caja is None:
            return ""
        return caja.get("1.0", "end-1c").strip()


if __name__ == "__main__":
    FacilitadorLegal().mainloop()