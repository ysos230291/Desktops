"""
Facilitador Legal - Archivo unificado
-------------------------------------
Barra superior con 4 botones:
  1) Escritura Pública
  2) Registro Mercantil
  3) C Cuenta Bancaria   (pendiente)
  4) NIT

El botón inferior de cada módulo siempre dice "Guardar".

Funciona sin internet. Requiere:  pip install pdfplumber
"""

import os
import re
import tkinter as tk
from tkinter import filedialog, messagebox

import pdfplumber

NO_ENCONTRADO = "No encontrado"
DASH = r"[-–—]"


# ======================================================================
#  UTILIDADES COMUNES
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


def un_solo_renglon(texto):
    return " ".join(texto.split())


def generar_txt_desde_campos(campos_valores, ruta_pdf, nombre_archivo):
    carpeta = os.path.dirname(os.path.abspath(ruta_pdf))
    ruta_txt = os.path.join(carpeta, nombre_archivo)

    lineas = []
    for etiqueta, valor in campos_valores:
        lineas.append(etiqueta)
        lineas.append(valor)
        lineas.append("")

    with open(ruta_txt, "w", encoding="utf-8-sig") as f:
        f.write("\n".join(lineas))
    return ruta_txt


# ======================================================================
#  MÓDULO 1: ESCRITURA PÚBLICA
# ======================================================================
FIN_EP = r"(?=\s*" + DASH + r"{2,})"


def ep_extraer_nombre(texto):
    valor = buscar(
        r"ESCRITURA\s+P[ÚU]BLICA\s+DE\s+CONSTITUCI[ÓO]N\s+DE\s+(.+?)" + FIN_EP,
        texto,
    )
    if valor == NO_ENCONTRADO:
        return valor
    valor = normalizar_comillas(valor)
    valor = re.sub(r'(?<=")\s*\.\s*$', "", valor)
    return valor.strip()


def ep_extraer_numero(texto):
    return buscar(r"N[ÚU]MERO\s*:\s*[-–—\s]*([^.\-–—]+)", texto)


def ep_extraer_fecha(texto):
    return buscar(
        r"\bEn\s+[^.]{1,200}?,\s*a\s+los\s+(.+?)(?=\s*(?:\.|" + DASH + r"{2,}))",
        texto,
    )


def ep_extraer_notario(texto):
    con_ante = buscar(r"ANTE\s+M[IÍ]\s*:\s*[-–—\s]*(.+?)" + FIN_EP, texto)
    sin_ante = buscar(r"(LICENCIAD[AO]\s.+?)" + FIN_EP, texto, flags=0)
    return primero_encontrado(con_ante, sin_ante)


def ep_extraer_representante(texto):
    return buscar(
        r"(?:DECISI[ÓO]N|ACUERDO)\s+N[ÚU]MERO\s+1\s*:\s*Designar\s+"
        r"(?:como\s+\S+\s+)?a\s+(.+?)" + FIN_EP,
        texto,
    )


def ep_extraer_domicilio(texto):
    estatutos = buscar(r"(El\s+domicilio\s+Social\s+se\s+establece\s.+?)" + FIN_EP, texto)
    clausula = buscar(
        r"(La\s+sociedad\s+[^.:;]{0,60}?domicilio\s+en\s+[^.;]+\.)", texto
    )
    return primero_encontrado(estatutos, clausula)


def ep_extraer_objeto(texto):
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
        resto,
        re.IGNORECASE,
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
    return extraer_escritura_desde_texto(leer_pdf(ruta_pdf))


def extraer_escritura_desde_texto(texto_crudo):
    texto = limpiar(texto_crudo)
    if not texto:
        raise ValueError(
            "No se pudo leer texto del PDF. Puede ser un PDF escaneado "
            "(requeriría OCR)."
        )
    return {
        "nombre": ep_extraer_nombre(texto),
        "numero": ep_extraer_numero(texto),
        "fecha": ep_extraer_fecha(texto),
        "notario": ep_extraer_notario(texto),
        "representante": ep_extraer_representante(texto),
        "domicilio": ep_extraer_domicilio(texto),
        "objeto": ep_extraer_objeto(texto),
    }


# ======================================================================
#  MÓDULO 2: REGISTRO MERCANTIL
# ======================================================================
def rm_extraer_fecha_inscripcion(texto):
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
    dia = re.sub(r"\s+", "", m.group(1))
    mes = re.sub(r"\s+", "", m.group(2)).lower()
    anio = re.sub(r"\s+", "", m.group(3))
    return f"{dia} de {mes} de {anio}"


def rm_extraer_jurisdiccion(texto):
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
    return un_solo_renglon(m.group(1))


def rm_extraer_tomo(texto):
    patron = r"T\s*o\s*m\s*o\s*:\s*([IVXLCDM](?:\s*[IVXLCDM])*)\s*,"
    m = re.search(patron, texto, re.IGNORECASE)
    if not m:
        return NO_ENCONTRADO
    return limpiar(m.group(1))


def rm_extraer_folio(texto):
    patron = r"F\s*o\s*l\s*i\s*o\s*:\s*(\d(?:\s*\d)*)\s*,"
    m = re.search(patron, texto, re.IGNORECASE)
    if not m:
        return NO_ENCONTRADO
    return limpiar(m.group(1))


def rm_extraer_hoja(texto):
    patron = r"H\s*o\s*j\s*a\s*:\s*(\d(?:\s*\d)*)\s*,"
    m = re.search(patron, texto, re.IGNORECASE)
    if not m:
        return NO_ENCONTRADO
    return limpiar(m.group(1))


def rm_extraer_libro(texto):
    patron = r"L\s*i\s*b\s*r\s*o\s*:\s*([0-9A-Za-zÁÉÍÓÚÑ](?:\s*[0-9A-Za-zÁÉÍÓÚÑ])*)\s*,"
    m = re.search(patron, texto, re.IGNORECASE)
    if not m:
        return NO_ENCONTRADO
    return limpiar(m.group(1))


def extraer_registro(ruta_pdf):
    return extraer_registro_desde_texto(leer_pdf(ruta_pdf))


def extraer_registro_desde_texto(texto_crudo):
    texto = limpiar(texto_crudo)
    if not texto:
        raise ValueError(
            "No se pudo leer texto del PDF. Puede ser un PDF escaneado "
            "(requeriría OCR)."
        )
    return {
        "fecha_inscripcion": rm_extraer_fecha_inscripcion(texto),
        "jurisdiccion": rm_extraer_jurisdiccion(texto),
        "tomo": rm_extraer_tomo(texto),
        "folio": rm_extraer_folio(texto),
        "hoja": rm_extraer_hoja(texto),
        "libro": rm_extraer_libro(texto),
    }


CAMPOS_REGISTRO_MERCANTIL = [
    ("fecha_inscripcion", "Fecha de inscripción", 1, "Fecha de inscripción:"),
    ("jurisdiccion", "Jurisdicción", 2, "Jurisdicción:"),
    ("tomo", "Tomo", 1, "Tomo:"),
    ("folio", "Folio", 1, "Folio:"),
    ("hoja", "Hoja", 1, "Hoja:"),
    ("libro", "Libro", 1, "Libro:"),
]


# ======================================================================
#  MÓDULO 4: NIT
# ======================================================================
def nit_extraer_nit(texto):
    return buscar(r"\bNIT\s*:\s*([0-9]+)", texto)


def nit_extraer_titular(texto):
    return buscar(
        r"\bNombre\s*:\s*(.+?)"
        r"(?=\s*(?:Fecha\s+de\s+inscripci[óo]n\s+fiscal\s*:|\d{2,6}\s*-\s*\d{2,6}\s*-|$))",
        texto,
    )


def nit_extraer_fecha_inscripcion(texto):
    return buscar(
        r"Fecha\s+de\s+inscripci[óo]n\s+fiscal\s*:\s*([0-9]{2}/[0-9]{2}/[0-9]{4})",
        texto,
    )


def nit_extraer_folio(texto):
    return buscar(r"\bFolio\s*:\s*([0-9]+)", texto)


def nit_extraer_codigo_barras(texto):
    return buscar(r"(\d{2,6}(?:\s*-\s*\d{2,6}){2,})", texto)


def extraer_nit(ruta_pdf):
    return extraer_nit_desde_texto(leer_pdf(ruta_pdf))


def extraer_nit_desde_texto(texto_crudo):
    texto = limpiar(texto_crudo)
    if not texto:
        raise ValueError(
            "No se pudo leer texto del PDF. Puede ser un PDF escaneado "
            "(requeriría OCR)."
        )
    return {
        "nit": nit_extraer_nit(texto),
        "titular": nit_extraer_titular(texto),
        "fecha_inscripcion": nit_extraer_fecha_inscripcion(texto),
        "folio": nit_extraer_folio(texto),
        "codigo_barras": nit_extraer_codigo_barras(texto),
    }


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

        botones = [
            ("Escritura Pública", self.abrir_escritura_publica),
            ("Registro Mercantil", self.abrir_registro_mercantil),
            ("C Cuenta Bancaria", self.abrir_cuenta_bancaria),
            ("NIT", self.abrir_nit),
        ]
        for texto, comando in botones:
            tk.Button(
                barra,
                text=texto,
                font=("Segoe UI", 11, "bold"),
                bg="#34508c", fg="white",
                activebackground="#4a68a8", activeforeground="white",
                relief="flat", padx=20, pady=8, cursor="hand2",
                command=comando,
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

    # ---------- Utilidades de UI ----------
    def _crear_encabezado(self, titulo, ruta):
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
            self.area, text=titulo,
            font=("Segoe UI", 18, "bold"), bg="#f4f6fa", fg="#1f2a44",
        ).pack(anchor="w", padx=30, pady=(10, 2))
        tk.Label(
            self.area,
            text=f"Archivo: {os.path.basename(ruta)}",
            font=("Segoe UI", 9), bg="#f4f6fa", fg="#555555",
            wraplength=820, justify="left",
        ).pack(anchor="w", padx=30, pady=(0, 8))

    def _crear_boton_guardar(self, comando):
        marco_boton = tk.Frame(self.area, bg="#f4f6fa")
        marco_boton.pack(side="bottom", fill="x", padx=30, pady=(5, 15))
        tk.Button(
            marco_boton,
            text="Guardar",
            font=("Segoe UI", 12, "bold"),
            bg="#2e7d32", fg="white",
            activebackground="#3e9142", activeforeground="white",
            relief="flat", padx=25, pady=10, cursor="hand2",
            command=comando,
        ).pack(side="right")

    def _crear_area_scroll(self):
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

        return interior

    def _agregar_campos(self, interior, campos):
        for clave, etiqueta, alto in campos:
            tk.Label(
                interior, text=etiqueta,
                font=("Segoe UI", 10, "bold"), bg="#f4f6fa", fg="#1f2a44",
            ).pack(anchor="w")
            caja = tk.Text(interior, height=alto, font=("Segoe UI", 10), wrap="word")
            caja.insert("1.0", self._datos_actuales[clave])
            caja.pack(fill="x", pady=(2, 10))
            self._cajas[clave] = caja

    def _leer_caja(self, clave):
        caja = self._cajas.get(clave)
        if caja is None:
            return ""
        return caja.get("1.0", "end-1c").strip()

    # ---------- Módulo 1: Escritura Pública ----------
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
        self._mostrar_escritura(ruta, datos)

    def _mostrar_escritura(self, ruta, datos):
        self._limpiar_area()
        self._datos_actuales = datos
        self._crear_encabezado("Escritura Pública", ruta)
        self._crear_boton_guardar(self._guardar_escritura_txt)
        interior = self._crear_area_scroll()

        campos = [
            ("nombre", "Nombre y denominación", 2),
            ("numero", "Número de escritura notarial", 1),
            ("fecha", "Fecha de emisión", 1),
            ("notario", "Notario que autoriza, su competencia y sede notarial", 3),
            ("representante", "Quién representa", 3),
            ("domicilio", "Domicilio social", 3),
            ("objeto", "Objeto", 5),
        ]
        self._agregar_campos(interior, campos)

    def _guardar_escritura_txt(self):
        if not self._ruta_pdf_actual:
            messagebox.showwarning("Aviso", "No hay ningún PDF cargado.")
            return
        try:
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
            ruta_txt = generar_txt_desde_campos(
                campos_valores, self._ruta_pdf_actual, "escritura_extraccion.txt"
            )
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo guardar el TXT:\n{e}")
            return
        messagebox.showinfo("Listo", f"TXT guardado en:\n{ruta_txt}")

    # ---------- Módulo 2: Registro Mercantil ----------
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
        self._mostrar_registro(ruta, datos)

    def _mostrar_registro(self, ruta, datos):
        self._limpiar_area()
        self._datos_actuales = datos
        self._crear_encabezado("Registro Mercantil", ruta)
        self._crear_boton_guardar(self._guardar_registro_txt)
        interior = self._crear_area_scroll()

        campos = [
            (clave, etiqueta, alto)
            for clave, etiqueta, alto, _ in CAMPOS_REGISTRO_MERCANTIL
        ]
        self._agregar_campos(interior, campos)

    def _guardar_registro_txt(self):
        if not self._ruta_pdf_actual:
            messagebox.showwarning("Aviso", "No hay ningún PDF cargado.")
            return
        try:
            campos_valores = [
                (etiqueta_txt, self._leer_caja(clave))
                for clave, _, _, etiqueta_txt in CAMPOS_REGISTRO_MERCANTIL
            ]
            ruta_txt = generar_txt_desde_campos(
                campos_valores, self._ruta_pdf_actual, "registro_mercantil_extraccion.txt"
            )
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo guardar el TXT:\n{e}")
            return
        messagebox.showinfo("Listo", f"TXT guardado en:\n{ruta_txt}")

    # ---------- Módulo 3: C Cuenta Bancaria (pendiente) ----------
    def abrir_cuenta_bancaria(self):
        messagebox.showinfo(
            "C Cuenta Bancaria",
            "Este módulo aún no está implementado.\n"
            "Falta el archivo de la Fase 3 (Cuenta Bancaria).",
        )

    # ---------- Módulo 4: NIT ----------
    def abrir_nit(self):
        ruta = filedialog.askopenfilename(
            title="Seleccionar documento NIT",
            filetypes=[("Archivos PDF", "*.pdf")],
        )
        if not ruta:
            return
        try:
            datos = extraer_nit(ruta)
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo procesar el documento:\n{e}")
            return
        self._ruta_pdf_actual = ruta
        self._mostrar_nit(ruta, datos)

    def _mostrar_nit(self, ruta, datos):
        self._limpiar_area()
        self._datos_actuales = datos
        self._crear_encabezado("NIT", ruta)
        self._crear_boton_guardar(self._guardar_nit_txt)
        interior = self._crear_area_scroll()

        campos = [
            ("nit", "NIT", 1),
            ("titular", "Titular", 2),
            ("fecha_inscripcion", "Fecha de inscripción fiscal", 1),
            ("folio", "Folio", 1),
            ("codigo_barras", "Número del código de barras", 2),
        ]
        self._agregar_campos(interior, campos)

    def _guardar_nit_txt(self):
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
            ruta_txt = generar_txt_desde_campos(
                campos_valores, self._ruta_pdf_actual, "nit_extraccion.txt"
            )
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo guardar el TXT:\n{e}")
            return
        messagebox.showinfo("Listo", f"TXT guardado en:\n{ruta_txt}")


if __name__ == "__main__":
    FacilitadorLegal().mainloop()