# =============================================================================
#  IMPORTS
# =============================================================================
from customtkinter import *
from tkinter import *
from tkinter import ttk
from tkinter import messagebox
from tkinter import filedialog
from datetime import datetime, date
import mysql.connector
import subprocess
from PIL import Image
from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.drawing.image import Image as XLImage
import os
import tempfile
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


# =============================================================================
#  RUTAS
# =============================================================================
FONDOS = "D:/departamento/fotos_gym/gym_fondos"
ICONO = os.path.join(FONDOS, "logo1.ico")
FONDO_1 = os.path.join(FONDOS, "1.jpg")
FONDO_7 = os.path.join(FONDOS, "7.jpg")
FONDO_LOBBY = os.path.join(FONDOS, "lobby.jpg")
FONDO_ASISTENCIA = os.path.join(FONDOS, "fondo_asistencia.jpg")


# =============================================================================
#  CONFIGURACION BD
# =============================================================================
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "",
    "database": "departamento",
}

def get_connection(with_db=True):
    cfg = dict(DB_CONFIG)
    if not with_db:
        cfg.pop("database", None)
    return mysql.connector.connect(**cfg)


# =============================================================================
#  FECHAS GLOBALES
# =============================================================================
fecha_actual = datetime.now().date()
fecha_hora_actual = datetime.now().strftime("%Y-%m-%d %I:%M:%S %p")


# =============================================================================
#  CALCULO DE EDAD DESDE EL CI CUBANO
# =============================================================================
def calcular_edad_desde_ci(ci):
    """Devuelve la edad en años a partir del CI cubano, o None si no se puede."""
    try:
        ci = str(ci).strip()
        if len(ci) < 11 or not ci[:6].isdigit() or not ci[6].isdigit():
            return None
        aa = int(ci[0:2])
        mm = int(ci[2:4])
        dd = int(ci[4:6])
        siglo = int(ci[6])
        if siglo == 9:
            anio = 1800 + aa
        elif siglo <= 5:
            anio = 1900 + aa
        else:  # 6, 7, 8
            anio = 2000 + aa
        nacimiento = date(anio, mm, dd)
        hoy = datetime.now().date()
        edad = hoy.year - nacimiento.year - ((hoy.month, hoy.day) < (nacimiento.month, nacimiento.day))
        return edad
    except Exception:
        return None


# =============================================================================
#  ESTILOS DE TABLAS
# =============================================================================
def estilos_tablas():
    style = ttk.Style()
    style.theme_use("default")

    style.configure("Treeview",
        background="#1e1e1e",
        foreground="#dcdcdc",
        fieldbackground="#1e1e1e",
        bordercolor="#3a3a3a",
        lightcolor="#1e1e1e",
        darkcolor="#1e1e1e",
        rowheight=28,
        font=("Segoe UI", 10),
        relief="flat",
        borderwidth=0,
    )

    style.configure("Treeview.Heading",
        background="#2a2a2a",
        foreground="#a0a0a0",
        relief="flat",
        borderwidth=0,
        font=("Segoe UI", 10, "bold"),
        padding=(5, 5),
    )

    style.map("Treeview",
        background=[("selected", "#2d4f6e"), ("active", "#2a2a2a")],
        foreground=[("selected", "#ffffff"), ("active", "#ffffff")],
    )

    style.map("Treeview.Heading",
        background=[("active", "#3a3a3a"), ("pressed", "#444444")],
        foreground=[("active", "#ffffff")],
    )

    style.configure("Treeview.Cell", padding=(5, 2))

    style.configure("Vertical.TScrollbar",
        background="#2a2a2a",
        troughcolor="#1e1e1e",
        arrowcolor="#888888",
        bordercolor="#1e1e1e",
        lightcolor="#2a2a2a",
        darkcolor="#2a2a2a",
    )

    style.map("Vertical.TScrollbar",
        background=[("active", "#3a3a3a"), ("pressed", "#444444")],
        arrowcolor=[("active", "#ffffff")],
    )

    style.configure("Horizontal.TScrollbar",
        background="#2a2a2a",
        troughcolor="#1e1e1e",
        arrowcolor="#888888",
        bordercolor="#1e1e1e",
        lightcolor="#2a2a2a",
        darkcolor="#2a2a2a",
    )

    style.map("Horizontal.TScrollbar",
        background=[("active", "#3a3a3a"), ("pressed", "#444444")],
        arrowcolor=[("active", "#ffffff")],
    )


# =============================================================================
#  CREACION DE USUARIO, BASE DE DATOS Y TABLAS
# =============================================================================
try:
    conn = get_connection(with_db=False)
    cursor = conn.cursor()
    try:
        cursor.execute("CREATE USER 'departamento'@'localhost' IDENTIFIED BY '123456';")
        conn.commit()
    except Exception:
        pass
    try:
        cursor.execute("""GRANT ALL PRIVILEGES ON *.* TO 'root'@'localhost' REQUIRE NONE
                          WITH GRANT OPTION MAX_QUERIES_PER_HOUR 0 MAX_CONNECTIONS_PER_HOUR 0
                          MAX_UPDATES_PER_HOUR 0 MAX_USER_CONNECTIONS 0;""")
        conn.commit()
    except Exception:
        pass
    cursor.close()
    conn.close()
except Exception as e:
    print(f"[BD] Error creando usuario: {e}")

try:
    conn = get_connection(with_db=False)
    cursor = conn.cursor()
    try:
        cursor.execute("CREATE DATABASE departamento CHARACTER SET = utf8mb4 COLLATE utf8mb4_spanish_ci;")
        conn.commit()
    except Exception:
        pass
    cursor.close()
    conn.close()
except Exception as e:
    print(f"[BD] Error creando base de datos: {e}")

try:
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("CREATE TABLE IF NOT EXISTS usuarios (Usuario VARCHAR(50), Password VARCHAR(50))")
        conn.commit()
    except Exception:
        pass
    cursor.close()
    conn.close()
except Exception as e:
    print(f"[BD] Error creando tabla usuarios: {e}")

try:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT Usuario FROM usuarios WHERE Usuario = 'departamento'")
    if cursor.fetchone() is None:
        cursor.execute("INSERT INTO usuarios (Usuario, Password) VALUES ('departamento', '123456')")
        conn.commit()
    cursor.close()
    conn.close()
except Exception as e:
    print(f"[BD] Error insertando usuario inicial: {e}")

try:
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""CREATE TABLE IF NOT EXISTS licencias (
                            codigo_lic VARCHAR(50) NOT NULL,
                            pass_economia VARCHAR(50) NOT NULL
                          ) ENGINE = InnoDB;""")
        conn.commit()
    except Exception:
        pass
    cursor.close()
    conn.close()
except Exception as e:
    print(f"[BD] Error creando tabla licencias: {e}")

try:
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""CREATE TABLE IF NOT EXISTS personas (
                            ID int(11) NOT NULL AUTO_INCREMENT,
                            CI varchar(15) NOT NULL,
                            Nombre varchar(50) NOT NULL,
                            Membresia varchar(15) NOT NULL,
                            Ministerio varchar(50) NOT NULL,
                            Bautizado varchar(10) NOT NULL,
                            PRIMARY KEY (ID)
                          ) ENGINE=InnoDB""")
        conn.commit()
    except Exception:
        pass
    cursor.close()
    conn.close()
except Exception as e:
    print(f"[BD] Error creando tabla personas: {e}")


# =============================================================================
#  SERIAL DE LA PC (cacheado)
# =============================================================================
_serial_cache = None

def obtener_serial_pc():
    global _serial_cache
    if _serial_cache is not None:
        return _serial_cache
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_BIOS).SerialNumber"],
            capture_output=True, text=True, shell=False, timeout=10
        )
        serial = result.stdout.strip().lower()
        if serial == "":
            x = subprocess.run("wmic bios get serialnumber", shell=True, capture_output=True, text=True)
            lineas = x.stdout.splitlines()
            if len(lineas) >= 3:
                serial = lineas[2].strip().lower()
        _serial_cache = serial
        return serial
    except Exception:
        _serial_cache = ""
        return ""


# =============================================================================
#  AUTENTICACION
# =============================================================================
class Autenticacion(CTk):
    def __init__(self):
        super().__init__()
        self.title("Autenticacion")
        htotal = self.winfo_screenheight()
        wtotal = self.winfo_screenwidth()
        wventana = 400
        hventana = 200
        posx = round(wtotal / 2 - wventana / 2)
        posy = round(htotal / 2 - hventana / 2)
        self.geometry(f"+{posx}+{posy}")
        self.geometry("400x200")
        self.resizable(False, False)
        self.iconbitmap(ICONO)

        self.imagen = CTkImage(light_image=Image.open(FONDO_1), size=(400, 200))
        self.label_image = CTkLabel(self, image=self.imagen, text="")
        self.label_image.place(x=0, y=0)

        self.label_usuario = CTkLabel(self, text="Usuario:", font=("Times New Roman", 16), fg_color="black")
        self.label_usuario.place(x=63, y=20)
        self.texto_usuario = CTkEntry(self)
        self.texto_usuario.place(x=200, y=20)

        self.label_usuariolabel_pass = CTkLabel(self, text="Contraseña:", font=("Times New Roman", 16), fg_color="black")
        self.label_usuariolabel_pass.place(x=40, y=70)
        self.texto_pass = CTkEntry(self, show="*")
        self.texto_pass.place(x=200, y=70)

        global autorizacion
        autorizacion = []

        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT Usuario, Password FROM usuarios")
            for index in cursor:
                autorizacion.append(index)
            cursor.close()
            conn.close()
        except Exception as e:
            print(f"[Auth] Error cargando usuarios: {e}")

        def codigo_btn_iniciar():
            lic = ""
            try:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("SELECT codigo_lic FROM licencias")
                for index in cursor:
                    lic = index[0]
                cursor.close()
                conn.close()
            except Exception as e:
                print(f"[Auth] Error leyendo licencia: {e}")

            if lic == "":
                autenticacion.withdraw()
                NuevaLicencia()
            else:
                abecedario_normal = "qwertyuiopasdfghjklñzxcvbnm0123456789"
                abecedario_enc = "qwyu678iopamghj012ñ3sdfertklzxcvbn459"
                lista_abe_normal = list(abecedario_normal)
                lista_abe_enc = list(abecedario_enc)
                texto_encriptado = lic
                texto_normal = ""
                lista_normal = []
                lista_enc = list(texto_encriptado)
                for i in range(len(lista_enc)):
                    for j in range(len(lista_abe_enc)):
                        if lista_enc[i] == lista_abe_enc[j]:
                            lista_normal.append(lista_abe_normal[j])
                for index in range(len(lista_normal)):
                    texto_normal += lista_normal[index]

                try:
                    fecha = []
                    fecha.append(int(texto_normal[16:20]))
                    fecha.append(int(texto_normal[23:25]))
                    fecha.append(int(texto_normal[28:30]))
                    global fecha_vencimiento
                    fecha_vencimiento = date(fecha[0], fecha[1], fecha[2])
                except Exception:
                    messagebox.showinfo("Error", "La lic no es correcta")

                autenticar_usuario = False
                autenticar_pass = False
                for index in range(len(autorizacion)):
                    if self.texto_usuario.get() == autorizacion[index][0]:
                        autenticar_usuario = True
                        if self.texto_pass.get() == autorizacion[index][1]:
                            autenticar_pass = True
                            autenticacion.withdraw()
                            if fecha_vencimiento < fecha_actual:
                                self.withdraw()
                                self.texto_usuario.delete(0, END)
                                self.texto_pass.delete(0, END)
                                NuevaLicencia()
                            else:
                                self.withdraw()
                                self.texto_usuario.delete(0, END)
                                self.texto_pass.delete(0, END)
                                Lobby()
                if autenticar_usuario == False:
                    messagebox.showwarning("Error", "Usuario incorrecto")
                else:
                    if autenticar_pass == False:
                        messagebox.showwarning("Error", "Contraseña incorrecta")

        self.btn_iniciar = CTkButton(self, text="Iniciar", command=codigo_btn_iniciar, width=200)
        self.btn_iniciar.place(x=100, y=160)


# =============================================================================
#  NUEVA LICENCIA
# =============================================================================
class NuevaLicencia(CTkToplevel):
    def __init__(self):
        self = CTkToplevel()
        self.title("Licencia")
        htotal = self.winfo_screenheight()
        wtotal = self.winfo_screenwidth()
        wventana = 300
        hventana = 200
        posx = round(wtotal / 2 - wventana / 2)
        posy = round(htotal / 2 - hventana / 2)
        self.geometry(f"+{posx}+{posy}")
        self.geometry("300x200")
        self.after(250, lambda: self.iconbitmap(ICONO))
        self.resizable(False, False)
        self.lift()
        self.attributes('-topmost', True)
        self.after(200, lambda: self.attributes('-topmost', False))

        self.imagen = CTkImage(light_image=Image.open(FONDO_7), size=(300, 200))
        self.label_image = CTkLabel(self, image=self.imagen, text="")
        self.label_image.place(x=0, y=0)

        self.label = CTkLabel(self, text="Introduzca la licencia nueva", font=("Times New Roman", 14))
        self.label.place(x=60, y=20)
        self.texto = CTkEntry(self, width=200)
        self.texto.place(x=60, y=80)

        def codigo_btn_aceptar_nueva_licencia():
            try:
                serial_cmd = obtener_serial_pc()

                abecedario_normal = "qwertyuiopasdfghjklñzxcvbnm0123456789"
                abecedario_enc = "qwyu678iopamghj012ñ3sdfertklzxcvbn459"
                lista_abe_normal = list(abecedario_normal)
                lista_abe_enc = list(abecedario_enc)
                texto_encriptado = self.texto.get()
                texto_normal = ""
                lista_normal = []
                lista_enc = list(texto_encriptado)
                for i in range(len(lista_enc)):
                    for j in range(len(lista_abe_enc)):
                        if lista_enc[i] == lista_abe_enc[j]:
                            lista_normal.append(lista_abe_normal[j])
                for index in range(len(lista_normal)):
                    texto_normal += lista_normal[index]

                fecha = []
                serial_txt = texto_normal[36:]
                fecha.append(int(texto_normal[16:20]))
                fecha.append(int(texto_normal[23:25]))
                fecha.append(int(texto_normal[28:30]))
                global fecha_vencimiento
                fecha_vencimiento = date(fecha[0], fecha[1], fecha[2])

                if serial_cmd == serial_txt:
                    conn = get_connection()
                    cursor = conn.cursor()
                    cursor.execute("SELECT codigo_lic FROM licencias")
                    licencia_vacia = True
                    for index in cursor:
                        if index is not None:
                            licencia_vacia = False
                    if licencia_vacia:
                        cursor.execute("INSERT INTO licencias (codigo_lic) VALUES (%s)", (texto_encriptado,))
                    else:
                        cursor.execute("UPDATE licencias SET codigo_lic = %s", (texto_encriptado,))
                    conn.commit()
                    cursor.close()
                    conn.close()

                    if fecha_vencimiento < fecha_actual:
                        messagebox.showinfo("Error", "Licencia Inservible")
                    else:
                        self.destroy()
                        Lobby()
                else:
                    messagebox.showinfo("Error", "Licencia Inservible. Estas en una pc incorrecta")
            except Exception:
                messagebox.showinfo("Error", "Licencia Inservible")

        def cancelar_nueva_lic():
            self.destroy()

        self.btn_aceptar = CTkButton(self, text="Aceptar", command=codigo_btn_aceptar_nueva_licencia, width=100, height=30)
        self.btn_aceptar.place(x=30, y=160)
        self.btn_cancelar = CTkButton(self, text="Cancelar", command=cancelar_nueva_lic, width=100, height=30)
        self.btn_cancelar.place(x=170, y=160)


# =============================================================================
#  LOBBY
# =============================================================================
class Lobby(CTkToplevel):
    def __init__(self):
        self = CTkToplevel()
        htotal = self.winfo_screenheight()
        wtotal = self.winfo_screenwidth()
        wventana = 1300
        hventana = 700
        posx = round(wtotal / 2 - wventana / 2)
        posy = round(htotal / 2 - hventana / 2)
        self.geometry(f"+{posx}+{posy}")
        self.geometry("1300x700")
        self.title("98 MPH")
        self.after(250, lambda: self.iconbitmap(ICONO))
        self.resizable(False, False)
        self.lift()
        self.attributes('-topmost', True)
        self.after(200, lambda: self.attributes('-topmost', False))

        self.imagen = CTkImage(light_image=Image.open(FONDO_LOBBY), size=(1300, 700))
        self.label_image = CTkLabel(self, image=self.imagen, text="")
        self.label_image.place(x=0, y=0)

        firma = "Vence (" + str(fecha_vencimiento) + ")"
        self.label_departamento = CTkLabel(self, text=firma, font=("Times New Roman", 16))
        self.label_departamento.place(x=1150, y=650)

        def cerrar_programa():
            try:
                self.destroy()
            except Exception:
                pass
            try:
                autenticacion.destroy()
            except Exception:
                pass

        self.protocol("WM_DELETE_WINDOW", cerrar_programa)

        def cerrar_cesion():
            self.destroy()
            autenticacion.deiconify()

        self.menu = Menu(self)
        self.config(menu=self.menu, width="200", height="100")

        def agregar_usuario():
            UsuarioAgregar()

        def eliminar_usuario():
            EliminarUsuario()

        usuario_menu = Menu(self.menu, tearoff=0)
        usuario_menu.add_command(label="Agregar", command=agregar_usuario)
        usuario_menu.add_command(label="Eliminar", command=eliminar_usuario)

        def personas():
            Personas()

        def agregar_nueva_licencia():
            NuevaLicencia()

        def salva_lobby():
            pass

        def estadistica():
            Estadisticas()

        self.menu.add_cascade(label="Estadisticas", command=estadistica)
        self.menu.add_cascade(label="Personas", command=personas)
        self.menu.add_cascade(label="Salva", command=salva_lobby)
        self.menu.add_cascade(label="Usuarios", menu=usuario_menu)
        self.menu.add_cascade(label="Licencia", command=agregar_nueva_licencia)
        self.menu.add_cascade(label="Cerrar", command=cerrar_cesion)


# =============================================================================
#  USUARIO AGREGAR
# =============================================================================
class UsuarioAgregar(CTkToplevel):
    def __init__(self):
        self = CTkToplevel()
        self.title("Agregar Usuario")
        htotal = self.winfo_screenheight()
        wtotal = self.winfo_screenwidth()
        wventana = 400
        hventana = 300
        posx = round(wtotal / 2 - wventana / 2)
        posy = round(htotal / 2 - hventana / 2)
        self.geometry(f"+{posx}+{posy}")
        self.geometry("400x300")
        self.resizable(False, False)
        self.after(250, lambda: self.iconbitmap(ICONO))
        self.lift()
        self.attributes('-topmost', True)
        self.after(200, lambda: self.attributes('-topmost', False))

        self.imagen = CTkImage(light_image=Image.open(FONDO_ASISTENCIA), size=(400, 300))
        self.label_image = CTkLabel(self, image=self.imagen, text="")
        self.label_image.place(x=0, y=0)

        self.label_nombre = CTkLabel(self, text="Usuario:", font=("Times New Roman", 14))
        self.label_nombre.place(x=50, y=50)
        self.label_pass = CTkLabel(self, text="Contraseña:", font=("Times New Roman", 14))
        self.label_pass.place(x=50, y=90)
        self.label_confirmar = CTkLabel(self, text="Confirmar:", font=("Times New Roman", 14))
        self.label_confirmar.place(x=50, y=130)

        self.texto_nombre = CTkEntry(self)
        self.texto_nombre.place(x=200, y=55)
        self.texto_pass = CTkEntry(self, show="*")
        self.texto_pass.place(x=200, y=95)
        self.texto_confirmar = CTkEntry(self, show="*")
        self.texto_confirmar.place(x=200, y=135)

        def codigo_btn_aceptar_usuarios_agregar():
            try:
                if self.texto_pass.get() == self.texto_confirmar.get():
                    conn = get_connection()
                    cursor = conn.cursor()
                    cursor.execute("INSERT INTO usuarios (Usuario, Password) VALUES (%s, %s)",
                                   (self.texto_nombre.get(), self.texto_pass.get()))
                    conn.commit()
                    cursor.close()
                    conn.close()
                    autorizacion.append((self.texto_nombre.get(), self.texto_pass.get()))
                    self.destroy()
                else:
                    messagebox.showwarning("Error", "Confirmacion incorrecta")
            except Exception:
                messagebox.showinfo("Error", "No se pudo agregar el usuario")

        def codigo_btn_cancelar_usuarios_agregar():
            self.destroy()

        self.btn_aceptar = CTkButton(self, text="Aceptar", command=codigo_btn_aceptar_usuarios_agregar, width=150, height=30)
        self.btn_aceptar.place(x=30, y=200)
        self.btn_cancelar = CTkButton(self, text="Cancelar", command=codigo_btn_cancelar_usuarios_agregar, width=150, height=30)
        self.btn_cancelar.place(x=220, y=200)


# =============================================================================
#  ELIMINAR USUARIO
# =============================================================================
class EliminarUsuario(CTkToplevel):
    def __init__(self):
        self = CTkToplevel()
        self.title("Eliminar")
        htotal = self.winfo_screenheight()
        wtotal = self.winfo_screenwidth()
        wventana = 400
        hventana = 300
        posx = round(wtotal / 2 - wventana / 2)
        posy = round(htotal / 2 - hventana / 2)
        self.geometry(f"+{posx}+{posy}")
        self.geometry("400x300")
        self.resizable(False, False)
        self.after(250, lambda: self.iconbitmap(ICONO))
        self.lift()
        self.attributes('-topmost', True)
        self.after(200, lambda: self.attributes('-topmost', False))

        self.imagen = CTkImage(light_image=Image.open(FONDO_ASISTENCIA), size=(400, 300))
        self.label_image = CTkLabel(self, image=self.imagen, text="")
        self.label_image.place(x=0, y=0)

        self.label_nombre = CTkLabel(self, text="Usuario:", font=("Times New Roman", 14))
        self.label_nombre.place(x=100, y=100)

        items_usuarios = []
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT Usuario FROM usuarios")
            for index in cursor:
                items_usuarios.append(index[0])
            cursor.close()
            conn.close()
        except Exception as e:
            print(f"[EliminarUsuario] Error cargando usuarios: {e}")

        texto_nombre_usuario_eliminar = CTkComboBox(self, values=items_usuarios)
        texto_nombre_usuario_eliminar.place(x=200, y=100)

        def codigo_btn_eliminar_usuarios_eliminar():
            try:
                if texto_nombre_usuario_eliminar.get() == "departamento":
                    messagebox.showinfo("Error", "Ese usuario no puede eliminarse")
                else:
                    for i in autorizacion:
                        if texto_nombre_usuario_eliminar.get() == i[0]:
                            cuidado = messagebox.askquestion("Delete", "Se borrara el Usuario")
                            if cuidado == "yes":
                                usuario_existe = False
                                indice_a_elminar = 0
                                for index in range(len(autorizacion)):
                                    if texto_nombre_usuario_eliminar.get() == autorizacion[index][0]:
                                        indice_a_elminar = index
                                        usuario_existe = True
                                if usuario_existe:
                                    autorizacion.pop(indice_a_elminar)

                                conn = get_connection()
                                cursor = conn.cursor()
                                usuario = texto_nombre_usuario_eliminar.get()
                                cursor.execute("DELETE FROM usuarios WHERE Usuario=%s", (usuario,))
                                conn.commit()

                                items_usuarios = []
                                cursor.execute("SELECT Usuario FROM usuarios")
                                for index in cursor:
                                    items_usuarios.append(index[0])
                                texto_nombre_usuario_eliminar['values'] = items_usuarios
                                cursor.close()
                                conn.close()
            except Exception:
                messagebox.showinfo("Error", "No se pudo eliminar el usuario")

        def codigo_btn_cancelar_usuarios_eliminar():
            self.destroy()

        self.btn_eliminar = CTkButton(self, text="Eliminar", command=codigo_btn_eliminar_usuarios_eliminar, width=150, height=30)
        self.btn_eliminar.place(x=50, y=200)
        self.btn_cancelar = CTkButton(self, text="Cancelar", command=codigo_btn_cancelar_usuarios_eliminar, width=150, height=30)
        self.btn_cancelar.place(x=220, y=200)


# =============================================================================
#  PERSONAS
# =============================================================================
class Personas(CTkToplevel):
    def __init__(self):
        self = CTkToplevel()
        self.title("Personas")
        htotal = self.winfo_screenheight()
        wtotal = self.winfo_screenwidth()
        wventana = 1000
        hventana = 600
        posx = round(wtotal / 2 - wventana / 2)
        posy = round(htotal / 2 - hventana / 2)
        self.geometry(f"+{posx}+{posy}")
        self.geometry("1000x600")
        self.resizable(False, False)
        self.after(250, lambda: self.iconbitmap(ICONO))
        self.lift()
        self.attributes('-topmost', True)
        self.after(200, lambda: self.attributes('-topmost', False))

        self.imagen = CTkImage(light_image=Image.open(FONDO_7), size=(1000, 600))
        self.label_image = CTkLabel(self, image=self.imagen, text="")
        self.label_image.place(x=0, y=0)

        self.label1 = CTkLabel(self, text="-------------------- Tabla --------------------", font=("Times New Roman", 16))
        self.label1.place(x=100, y=30)

        self.texto_buscar_ci = CTkEntry(self, placeholder_text="Buscar por CI ...")
        self.texto_buscar_ci.place(x=100, y=110)
        self.texto_buscar_nombre = CTkEntry(self, placeholder_text="Buscar por nombre ...")
        self.texto_buscar_nombre.place(x=330, y=110)

        estilos_tablas()

        self.tabla = ttk.Treeview(self, columns=("CI", "Nombre", "Membresia", "Ministerio", "Bautizado"), show="headings")
        self.tabla.column("#0", width=100, anchor="center")
        self.tabla.column("CI", width=110, anchor="center")
        self.tabla.column("Nombre", width=200, anchor="center")
        self.tabla.column("Membresia", width=100, anchor="center")
        self.tabla.column("Ministerio", width=150, anchor="center")
        self.tabla.column("Bautizado", width=75, anchor="center")
        self.tabla.place(x=30, y=200)
        self.tabla.config(height=10)

        self.tabla.heading("#0", text="Id", anchor="center")
        self.tabla.heading("CI", text="CI", anchor="center")
        self.tabla.heading("Nombre", text="Nombre", anchor="center")
        self.tabla.heading("Membresia", text="Membresia", anchor="center")
        self.tabla.heading("Ministerio", text="Ministerio", anchor="center")
        self.tabla.heading("Bautizado", text="Bautizado", anchor="center")

        scrollbar = CTkScrollbar(self, command=self.tabla.yview, width=18)
        scrollbar.place(in_=self.tabla, relheigh=1, relx=1)
        self.tabla.config(yscrollcommand=scrollbar.set)

        def llenar_tabla(event=None):
            self.tabla.delete(*self.tabla.get_children())
            try:
                conn = get_connection()
                cursor = conn.cursor()
                buscar_ci = self.texto_buscar_ci.get().strip()
                buscar_nombre = self.texto_buscar_nombre.get().strip()
                sql = """SELECT ID, CI, Nombre, Membresia, Ministerio, Bautizado
                         FROM personas WHERE 1=1"""
                valores = []
                if buscar_ci != "":
                    sql += " AND CI LIKE %s"
                    valores.append(f"%{buscar_ci}%")
                if buscar_nombre != "":
                    sql += " AND Nombre LIKE %s"
                    valores.append(f"%{buscar_nombre}%")
                sql += " ORDER BY ID ASC"
                cursor.execute(sql, tuple(valores))
                for fila in cursor:
                    self.tabla.insert("", "end", text=str(fila[0]),
                                      values=(fila[1], fila[2], fila[3], fila[4], fila[5]))
                cursor.close()
                conn.close()
            except mysql.connector.Error as err:
                messagebox.showerror("Error", f"No se pudo cargar la tabla:\n{err}")
            except Exception as err:
                messagebox.showerror("Error", f"Error inesperado:\n{err}")

        self._job_tabla = None
        def llenar_tabla_debounce(event=None):
            if self._job_tabla:
                self.after_cancel(self._job_tabla)
            self._job_tabla = self.after(300, lambda: llenar_tabla(None))

        llenar_tabla(None)
        self.texto_buscar_ci.bind("<KeyRelease>", llenar_tabla_debounce)
        self.texto_buscar_nombre.bind("<KeyRelease>", llenar_tabla_debounce)

        self.label2 = CTkLabel(self, text="-------------------- Informacion --------------------", font=("Times New Roman", 16))
        self.label2.place(x=650, y=30)

        X_LABELS = 790
        self.modo_actual = "agregar"
        self.id_a_modificar = None

        def ejecutar_accion():
            conf = messagebox.askokcancel("Confirmar", "Se va a ejecutar la accion")
            if not conf:
                return
            try:
                if (self.texto_ci.get().strip() == "" or
                    self.texto_nombre.get().strip() == "" or
                    self.texto_membresia.get().strip() == "" or
                    self.texto_ministerio.get().strip() == "" or
                    self.texto_bautismo.get().strip() == ""):
                    messagebox.showwarning("Aviso", "Debe completar todos los campos")
                    return

                conn = get_connection()
                cursor = conn.cursor()

                if self.modo_actual == "agregar":
                    cursor.execute("SELECT CI FROM personas WHERE CI = %s", (self.texto_ci.get().strip(),))
                    if cursor.fetchone():
                        messagebox.showwarning("Aviso", "Ya existe una persona con esa CI")
                        cursor.close()
                        conn.close()
                        return
                    cursor.execute("""INSERT INTO personas (CI, Nombre, Membresia, Ministerio, Bautizado)
                                      VALUES (%s, %s, %s, %s, %s)""",
                                   (self.texto_ci.get().strip(),
                                    self.texto_nombre.get().strip(),
                                    self.texto_membresia.get(),
                                    self.texto_ministerio.get().strip(),
                                    self.texto_bautismo.get()))
                    conn.commit()
                    messagebox.showinfo("Exito", "Persona agregada correctamente")
                else:
                    cursor.execute("""UPDATE personas SET CI=%s, Nombre=%s, Membresia=%s,
                                      Ministerio=%s, Bautizado=%s WHERE ID=%s""",
                                   (self.texto_ci.get().strip(),
                                    self.texto_nombre.get().strip(),
                                    self.texto_membresia.get(),
                                    self.texto_ministerio.get().strip(),
                                    self.texto_bautismo.get(),
                                    self.id_a_modificar))
                    conn.commit()
                    messagebox.showinfo("Exito", "Persona modificada correctamente")

                cursor.close()
                conn.close()

                self.texto_ci.delete(0, END)
                self.texto_nombre.delete(0, END)
                self.texto_membresia.set("")
                self.texto_ministerio.delete(0, END)
                self.texto_bautismo.set("")
                self.segmento_modo.set("Agregar")
                cambiar_modo("Agregar")
                llenar_tabla(None)
            except mysql.connector.Error as err:
                messagebox.showerror("Error", f"No se pudo ejecutar la accion:\n{err}")
            except Exception as err:
                messagebox.showerror("Error", f"Error inesperado:\n{err}")

        self.btn_aceptar = CTkButton(self, text="Ejecutar", command=ejecutar_accion,
                                     width=150, height=40,
                                     fg_color="green", hover_color="#0a8a0a")
        self.btn_aceptar.place(x=730, y=520)

        def cambiar_modo(valor):
            if valor == "Agregar":
                self.btn_aceptar.configure(fg_color="green", hover_color="#0a8a0a")
                self.modo_actual = "agregar"
                self.id_a_modificar = None
                self.texto_ci.delete(0, END)
                self.texto_nombre.delete(0, END)
                self.texto_membresia.set("")
                self.texto_ministerio.delete(0, END)
                self.texto_bautismo.set("")
            else:
                self.btn_aceptar.configure(fg_color="#1f6aa5", hover_color="#144870")
                self.modo_actual = "modificar"

        self.modo_var = StringVar(value="Agregar")
        self.segmento_modo = CTkSegmentedButton(
            self, values=["Agregar", "Modificar"], variable=self.modo_var,
            font=("Times New Roman", 14), height=30, width=200,
            corner_radius=8, command=cambiar_modo
        )
        self.segmento_modo.set("Agregar")
        self.segmento_modo.place(x=750, y=65)

        Y_INICIO = 160
        ESPACIADO = 40

        self.label_ci0 = CTkLabel(self, text="CI:", font=("Times New Roman", 16), anchor="e", width=120)
        self.label_ci0.place(x=X_LABELS - 120, y=Y_INICIO)
        self.texto_ci = CTkEntry(self)
        self.texto_ci.place(x=800, y=Y_INICIO)

        self.label_nombre = CTkLabel(self, text="Nombre:", font=("Times New Roman", 16), anchor="e", width=120)
        self.label_nombre.place(x=X_LABELS - 120, y=Y_INICIO + ESPACIADO)
        self.texto_nombre = CTkEntry(self)
        self.texto_nombre.place(x=800, y=Y_INICIO + ESPACIADO)

        self.label_membresia = CTkLabel(self, text="Membresia:", font=("Times New Roman", 16), anchor="e", width=120)
        self.label_membresia.place(x=X_LABELS - 120, y=Y_INICIO + ESPACIADO * 2)
        self.texto_membresia = CTkComboBox(self, values=["Miembro", "Amigo"])
        self.texto_membresia.set("")
        self.texto_membresia.place(x=800, y=Y_INICIO + ESPACIADO * 2)

        self.label_ministerio = CTkLabel(self, text="Ministerio:", font=("Times New Roman", 16), anchor="e", width=120)
        self.label_ministerio.place(x=X_LABELS - 120, y=Y_INICIO + ESPACIADO * 3)
        self.texto_ministerio = CTkEntry(self)
        self.texto_ministerio.place(x=800, y=Y_INICIO + ESPACIADO * 3)

        self.label_bautismo = CTkLabel(self, text="Bautismo:", font=("Times New Roman", 16), anchor="e", width=120)
        self.label_bautismo.place(x=X_LABELS - 120, y=Y_INICIO + ESPACIADO * 4)
        self.texto_bautismo = CTkComboBox(self, values=["Si", "No"])
        self.texto_bautismo.set("")
        self.texto_bautismo.place(x=800, y=Y_INICIO + ESPACIADO * 4)

        def on_click(event):
            seleccion = self.tabla.selection()
            if seleccion:
                item = seleccion[0]
                id_cliente = self.tabla.item(item, "text")
                valores = self.tabla.item(item, "values")
                self.texto_ci.delete(0, END)
                self.texto_ci.insert(0, valores[0])
                self.texto_nombre.delete(0, END)
                self.texto_nombre.insert(0, valores[1])
                self.texto_membresia.set(valores[2])
                self.texto_ministerio.delete(0, END)
                self.texto_ministerio.insert(0, valores[3])
                self.texto_bautismo.set(valores[4])
                self.id_a_modificar = id_cliente
                self.segmento_modo.set("Modificar")
                cambiar_modo("Modificar")

        self.tabla.bind("<Double-1>", on_click)


# =============================================================================
#  VENTANA DETALLE
# =============================================================================
class VentanaDetalle(CTkToplevel):
    def __init__(self, filtro, titulo):
        super().__init__()
        self.title(titulo)

        wventana = 795
        hventana = 580
        htotal = self.winfo_screenheight()
        wtotal = self.winfo_screenwidth()
        posx = round(wtotal / 2 - wventana / 2)
        posy = round(htotal / 2 - hventana / 2)
        self.geometry(f"{wventana}x{hventana}+{posx}+{posy}")
        self.resizable(False, False)
        self.after(250, lambda: self.iconbitmap(ICONO))
        self.lift()
        self.attributes('-topmost', True)
        self.after(200, lambda: self.attributes('-topmost', False))

        self.configure(fg_color="#1e1e1e")

        self.label_titulo = CTkLabel(self, text=f"-------------------- {titulo} --------------------",
                                     font=("Times New Roman", 16), text_color="#dcdcdc", fg_color="#1e1e1e")
        self.label_titulo.place(x=wventana / 2, y=30, anchor="n")

        estilos_tablas()

        self.tabla = ttk.Treeview(self, columns=("CI", "Nombre", "Membresia", "Ministerio", "Bautizado"), show="headings")
        self.tabla.column("#0", width=100, anchor="center")
        self.tabla.column("CI", width=110, anchor="center")
        self.tabla.column("Nombre", width=200, anchor="center")
        self.tabla.column("Membresia", width=100, anchor="center")
        self.tabla.column("Ministerio", width=150, anchor="center")
        self.tabla.column("Bautizado", width=75, anchor="center")
        self.tabla.place(x=30, y=100)
        self.tabla.config(height=13)

        self.tabla.heading("#0", text="Id", anchor="center")
        self.tabla.heading("CI", text="CI", anchor="center")
        self.tabla.heading("Nombre", text="Nombre", anchor="center")
        self.tabla.heading("Membresia", text="Membresia", anchor="center")
        self.tabla.heading("Ministerio", text="Ministerio", anchor="center")
        self.tabla.heading("Bautizado", text="Bautizado", anchor="center")

        scrollbar = CTkScrollbar(self, command=self.tabla.yview, width=18)
        scrollbar.place(in_=self.tabla, relheigh=1, relx=1)
        self.tabla.config(yscrollcommand=scrollbar.set)

        def cargar_datos():
            self.tabla.delete(*self.tabla.get_children())
            try:
                conn = get_connection()
                cursor = conn.cursor()

                if filtro == "total":
                    cursor.execute("""SELECT ID, CI, Nombre, Membresia, Ministerio, Bautizado
                                      FROM personas ORDER BY ID ASC""")
                    filas = cursor.fetchall()
                elif filtro == "miembros":
                    cursor.execute("""SELECT ID, CI, Nombre, Membresia, Ministerio, Bautizado
                                      FROM personas WHERE Membresia = 'Miembro' ORDER BY ID ASC""")
                    filas = cursor.fetchall()
                elif filtro == "amigos":
                    cursor.execute("""SELECT ID, CI, Nombre, Membresia, Ministerio, Bautizado
                                      FROM personas WHERE Membresia = 'Amigo' ORDER BY ID ASC""")
                    filas = cursor.fetchall()
                elif filtro == "bautizados":
                    cursor.execute("""SELECT ID, CI, Nombre, Membresia, Ministerio, Bautizado
                                      FROM personas WHERE Bautizado = 'Si' ORDER BY ID ASC""")
                    filas = cursor.fetchall()
                elif filtro in ("varones", "hembras"):
                    cursor.execute("""SELECT ID, CI, Nombre, Membresia, Ministerio, Bautizado
                                      FROM personas ORDER BY ID ASC""")
                    todas = cursor.fetchall()
                    filas = []
                    for f in todas:
                        ci = str(f[1]).strip()
                        if len(ci) >= 10 and ci[9].isdigit():
                            if filtro == "varones" and int(ci[9]) % 2 == 0:
                                filas.append(f)
                            elif filtro == "hembras" and int(ci[9]) % 2 != 0:
                                filas.append(f)
                elif filtro == "salen":
                    cursor.execute("""SELECT ID, CI, Nombre, Membresia, Ministerio, Bautizado
                                      FROM personas ORDER BY ID ASC""")
                    todas = cursor.fetchall()
                    filas = []
                    for f in todas:
                        edad = calcular_edad_desde_ci(f[1])
                        if edad is not None and edad >= 18:
                            filas.append(f)
                else:
                    filas = []

                for f in filas:
                    self.tabla.insert("", "end", text=str(f[0]),
                                      values=(f[1], f[2], f[3], f[4], f[5]))

                cursor.close()
                conn.close()
            except Exception as err:
                messagebox.showerror("Error", f"No se pudieron cargar los datos:\n{err}")

        cargar_datos()

        def exportar_excel():
            try:
                fecha_hoy = datetime.now().strftime("%Y-%m-%d")
                nombre_default = f"{titulo}_{fecha_hoy}.xlsx"

                ruta = filedialog.asksaveasfilename(
                    title="Guardar tabla",
                    initialfile=nombre_default,
                    defaultextension=".xlsx",
                    filetypes=[("Excel", "*.xlsx")]
                )
                if ruta == "":
                    return

                wb = Workbook()
                ws = wb.active
                ws.title = titulo[:31]

                ws["A1"] = "Id"
                ws["B1"] = "CI"
                ws["C1"] = "Nombre"
                ws["D1"] = "Membresia"
                ws["E1"] = "Ministerio"
                ws["F1"] = "Bautizado"
                for col in ["A", "B", "C", "D", "E", "F"]:
                    ws[f"{col}1"].font = Font(size=12, bold=True)

                fila = 2
                for item in self.tabla.get_children():
                    id_ = self.tabla.item(item, "text")
                    valores = self.tabla.item(item, "values")
                    ws[f"A{fila}"] = id_
                    ws[f"B{fila}"] = valores[0]
                    ws[f"C{fila}"] = valores[1]
                    ws[f"D{fila}"] = valores[2]
                    ws[f"E{fila}"] = valores[3]
                    ws[f"F{fila}"] = valores[4]
                    fila += 1

                ws.column_dimensions["A"].width = 10
                ws.column_dimensions["B"].width = 15
                ws.column_dimensions["C"].width = 30
                ws.column_dimensions["D"].width = 15
                ws.column_dimensions["E"].width = 25
                ws.column_dimensions["F"].width = 12

                wb.save(ruta)
                messagebox.showinfo("Exito", f"Archivo guardado en:\n{ruta}")
            except Exception as err:
                messagebox.showerror("Error", f"No se pudo exportar el archivo:\n{err}")

        self.btn_exportar = CTkButton(self, text="Exportar", command=exportar_excel,
                                      width=150, height=35,
                                      fg_color="#1f6aa5", hover_color="#144870")
        self.btn_exportar.place(x=wventana / 2, y=520, anchor="n")


# =============================================================================
#  ESTADISTICAS
# =============================================================================
class Estadisticas(CTkToplevel):
    def __init__(self):
        self = CTkToplevel()
        self.title("Estadisticas")
        htotal = self.winfo_screenheight()
        wtotal = self.winfo_screenwidth()
        wventana = 1000
        hventana = 600
        posx = round(wtotal / 2 - wventana / 2)
        posy = round(htotal / 2 - hventana / 2)
        self.geometry(f"+{posx}+{posy}")
        self.geometry("1000x600")
        self.resizable(False, False)
        self.after(250, lambda: self.iconbitmap(ICONO))
        self.lift()
        self.attributes('-topmost', True)
        self.after(200, lambda: self.attributes('-topmost', False))

        self.configure(fg_color="#1e1e1e")

        def obtener_todos_los_datos():
            """Devuelve totales SIN contar a los que tienen 18+ (salen)."""
            membresia, bautismo = [], []
            masculino = femenino = 0
            total = miembros = amigos = bautizados = salen = 0
            try:
                conn = get_connection()
                cursor = conn.cursor()

                # Traer todas las personas
                cursor.execute("SELECT CI, Membresia, Bautizado FROM personas")
                todas = cursor.fetchall()
                cursor.close()
                conn.close()

                # Separar por edad
                membresia_dict = {}
                bautismo_dict = {}
                for (ci, mem, bau) in todas:
                    edad = calcular_edad_desde_ci(ci)
                    if edad is not None and edad >= 18:
                        salen += 1
                        continue  # NO se cuenta en nada más

                    # Solo menores de 18
                    total += 1
                    if mem == "Miembro":
                        miembros += 1
                    elif mem == "Amigo":
                        amigos += 1
                    if bau == "Si":
                        bautizados += 1

                    membresia_dict[mem] = membresia_dict.get(mem, 0) + 1
                    bautismo_dict[bau] = bautismo_dict.get(bau, 0) + 1

                    ci_s = str(ci).strip()
                    if len(ci_s) >= 10 and ci_s[9].isdigit():
                        if int(ci_s[9]) % 2 == 0:
                            masculino += 1
                        else:
                            femenino += 1

                membresia = list(membresia_dict.items())
                bautismo = list(bautismo_dict.items())

            except Exception as err:
                messagebox.showerror("Error", f"No se pudieron obtener los datos:\n{err}")

            return membresia, bautismo, masculino, femenino, total, miembros, amigos, bautizados, salen

        (datos_membresia, datos_bautismo, masculino, femenino,
         total, miembros, amigos, bautizados, salen) = obtener_todos_los_datos()

        etiquetas_membresia = [fila[0] for fila in datos_membresia] or ["Sin datos"]
        valores_membresia = [fila[1] for fila in datos_membresia] or [1]
        etiquetas_bautismo = [fila[0] for fila in datos_bautismo] or ["Sin datos"]
        valores_bautismo = [fila[1] for fila in datos_bautismo] or [1]

        etiquetas_sexo = []
        valores_sexo = []
        if masculino > 0:
            etiquetas_sexo.append("Masculino")
            valores_sexo.append(masculino)
        if femenino > 0:
            etiquetas_sexo.append("Femenino")
            valores_sexo.append(femenino)
        if not etiquetas_sexo:
            etiquetas_sexo = ["Sin datos"]
            valores_sexo = [1]

        varones = masculino
        hembras = femenino

        # ===== Graficos =====
        ANCHO_GRAFICO = 200
        ALTO_GRAFICO = 200
        X_IZQ = 30
        X_DER = 270
        Y_ARRIBA = 150
        X_ABAJO = 150
        Y_ABAJO = 400

        self.label_graficos = CTkLabel(self, text="Graficos", font=("Times New Roman", 18, "bold"),
                                       text_color="#dcdcdc", fg_color="#1e1e1e")
        self.label_graficos.place(x=250, y=20, anchor="n")

        plt.style.use("dark_background")

        fig1 = plt.Figure(figsize=(2.2, 2.2), dpi=90)
        fig1.patch.set_facecolor("#1e1e1e")
        ax1 = fig1.add_subplot(111)
        ax1.set_facecolor("#1e1e1e")
        ax1.pie(valores_membresia, labels=etiquetas_membresia, autopct="%1.1f%%",
                colors=["#2d4f6e", "#3a8a5a", "#8a6a3a", "#7a3a8a"],
                textprops={"color": "#dcdcdc", "fontsize": 8})
        ax1.set_title("Membresia", color="#dcdcdc", fontsize=10)
        canvas1 = FigureCanvasTkAgg(fig1, master=self)
        canvas1.draw()
        canvas1.get_tk_widget().place(x=X_IZQ, y=Y_ARRIBA, width=ANCHO_GRAFICO, height=ALTO_GRAFICO)

        fig2 = plt.Figure(figsize=(2.2, 2.2), dpi=90)
        fig2.patch.set_facecolor("#1e1e1e")
        ax2 = fig2.add_subplot(111)
        ax2.set_facecolor("#1e1e1e")
        ax2.pie(valores_bautismo, labels=etiquetas_bautismo, autopct="%1.1f%%",
                colors=["#2d4f6e", "#8a3a3a", "#3a8a5a", "#8a6a3a"],
                textprops={"color": "#dcdcdc", "fontsize": 8})
        ax2.set_title("Bautismo", color="#dcdcdc", fontsize=10)
        canvas2 = FigureCanvasTkAgg(fig2, master=self)
        canvas2.draw()
        canvas2.get_tk_widget().place(x=X_DER, y=Y_ARRIBA, width=ANCHO_GRAFICO, height=ALTO_GRAFICO)

        fig3 = plt.Figure(figsize=(2.2, 2.2), dpi=90)
        fig3.patch.set_facecolor("#1e1e1e")
        ax3 = fig3.add_subplot(111)
        ax3.set_facecolor("#1e1e1e")
        ax3.pie(valores_sexo, labels=etiquetas_sexo, autopct="%1.1f%%",
                colors=["#2d4f6e", "#8a3a6e", "#3a8a5a", "#8a6a3a"],
                textprops={"color": "#dcdcdc", "fontsize": 8})
        ax3.set_title("Sexo", color="#dcdcdc", fontsize=10)
        canvas3 = FigureCanvasTkAgg(fig3, master=self)
        canvas3.draw()
        canvas3.get_tk_widget().place(x=X_ABAJO, y=Y_ABAJO, width=ANCHO_GRAFICO, height=ALTO_GRAFICO)

        # ===== Informacion =====
        self.label_informacion = CTkLabel(self, text="Informacion", font=("Times New Roman", 18, "bold"),
                                          text_color="#dcdcdc", fg_color="#1e1e1e")
        self.label_informacion.place(x=750, y=20, anchor="n")

        Y_FILA = 120
        ESPACIO_FILA = 50
        X_LABEL = 560
        X_VALOR = 940

        def fila_resumen(y, etiqueta, valor, filtro, titulo_ventana):
            lbl = CTkLabel(self, text=etiqueta, font=("Times New Roman", 16),
                           text_color="#dcdcdc", fg_color="#1e1e1e")
            lbl.place(x=X_LABEL, y=y)
            lbl.bind("<Button-1>", lambda e, f=filtro, t=titulo_ventana: VentanaDetalle(f, t))
            lbl.configure(cursor="hand2")

            val = CTkLabel(self, text=str(valor), font=("Times New Roman", 16, "bold"),
                           text_color="#ffffff", fg_color="#1e1e1e")
            val.place(x=X_VALOR, y=y, anchor="ne")
            val.bind("<Button-1>", lambda e, f=filtro, t=titulo_ventana: VentanaDetalle(f, t))
            val.configure(cursor="hand2")

        fila_resumen(Y_FILA, "Total:", total, "total", "Total de personas")
        fila_resumen(Y_FILA + ESPACIO_FILA, "Miembros:", miembros, "miembros", "Miembros")
        fila_resumen(Y_FILA + ESPACIO_FILA * 2, "Amigos:", amigos, "amigos", "Amigos")
        fila_resumen(Y_FILA + ESPACIO_FILA * 3, "Bautizados:", bautizados, "bautizados", "Bautizados")
        fila_resumen(Y_FILA + ESPACIO_FILA * 4, "Varones:", varones, "varones", "Varones")
        fila_resumen(Y_FILA + ESPACIO_FILA * 5, "Hembras:", hembras, "hembras", "Hembras")
        fila_resumen(Y_FILA + ESPACIO_FILA * 6, "Salen:", salen, "salen", "Salen")

        # ===== Exportar (NO incluye "Salen") =====
        def exportar_excel():
            try:
                fecha_hoy = datetime.now().strftime("%Y-%m-%d")
                nombre_default = f"Estadistica_{fecha_hoy}.xlsx"
                ruta = filedialog.asksaveasfilename(
                    title="Guardar estadistica",
                    initialfile=nombre_default,
                    defaultextension=".xlsx",
                    filetypes=[("Excel", "*.xlsx")]
                )
                if ruta == "":
                    return

                wb = Workbook()
                ws = wb.active
                ws.title = "Estadisticas"

                ws["A1"] = "Estadisticas"
                ws["A1"].font = Font(size=16, bold=True)
                ws["A2"] = f"Generado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"

                ws["A4"] = "Concepto"
                ws["B4"] = "Cantidad"
                ws["A4"].font = Font(size=12, bold=True)
                ws["B4"].font = Font(size=12, bold=True)

                datos_tabla = [
                    ("Total", total), ("Miembros", miembros), ("Amigos", amigos),
                    ("Bautizados", bautizados), ("Varones", varones), ("Hembras", hembras),
                ]
                fila = 5
                for etiqueta, valor in datos_tabla:
                    ws[f"A{fila}"] = etiqueta
                    ws[f"B{fila}"] = valor
                    fila += 1

                ws["D4"] = "Membresia"; ws["D4"].font = Font(size=12, bold=True)
                ws["G4"] = "Bautismo";  ws["G4"].font = Font(size=12, bold=True)
                ws["J4"] = "Sexo";      ws["J4"].font = Font(size=12, bold=True)

                tmp_files = []
                for fig in (fig1, fig2, fig3):
                    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
                    tmp_files.append(tmp.name)
                    fig.savefig(tmp.name, facecolor=fig.get_facecolor(), dpi=100)
                    tmp.close()

                ANCHO_IMG = 260
                ALTO_IMG = 220
                for tmp_name, celda in zip(tmp_files, ["D5", "G5", "J5"]):
                    img = XLImage(tmp_name)
                    img.width = ANCHO_IMG
                    img.height = ALTO_IMG
                    ws.add_image(img, celda)

                ws.column_dimensions["A"].width = 15
                ws.column_dimensions["B"].width = 12
                for col in ["C", "D", "E", "F", "G", "H", "I", "J", "K", "L"]:
                    ws.column_dimensions[col].width = 12

                wb.save(ruta)
                for tmp in tmp_files:
                    try:
                        os.remove(tmp)
                    except Exception:
                        pass
                messagebox.showinfo("Exito", f"Archivo guardado en:\n{ruta}")
            except Exception as err:
                messagebox.showerror("Error", f"No se pudo exportar el archivo:\n{err}")

        self.btn_exportar = CTkButton(self, text="Exportar", command=exportar_excel,
                                      width=200, height=40,
                                      fg_color="#1f6aa5", hover_color="#144870")
        self.btn_exportar.place(x=750, y=520, anchor="n")


# =============================================================================
#  ARRANQUE
# =============================================================================
autenticacion = Autenticacion()
autenticacion.mainloop()