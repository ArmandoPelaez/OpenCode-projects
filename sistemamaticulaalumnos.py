import os
import sqlite3
from dataclasses import dataclass
from datetime import date, datetime
from typing import Optional
from pathlib import Path


# Intentamos importar colorama para mejorar la visualización en la consola.
# En caso de que no esté disponible, definimos una clase sin mucho mas que para evitar errores
# el sistema no va a tener los colores, pero seguirá funcionando.
# En caso de querer usar colores seguir las instrucciones del archivo requirements.txt para instalar colorama.   
try:
    from colorama import Fore, Style, just_fix_windows_console
    just_fix_windows_console()
except ImportError:
    class SinColor:
        def __getattr__(self, nombre):
            return ""

    Fore = SinColor()
    Style = SinColor()

# Base de datos y conexión

DB_FILENAME = "instituto.db"
# Guardar la base de datos junto a los archivos de la aplicación.
DB_FILE = Path(__file__).resolve().parent / DB_FILENAME


def get_connection() -> sqlite3.Connection:
    """Devuelve una conexión SQLite configurada para el proyecto."""
    conexion = sqlite3.connect(str(DB_FILE))
    conexion.row_factory = sqlite3.Row
    return conexion

def inicializar_bd():
    with get_connection() as conexion:
        cursor = conexion.cursor()

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS alumnos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            apellido TEXT NOT NULL,
            edad INTEGER CHECK (edad >= 5 AND edad <= 120),
            curso TEXT NOT NULL,
            prematriculado boolean DEFAULT 0,
            matriculado boolean DEFAULT 0, 
            vencimiento_prematricula DATE,                            
            email TEXT UNIQUE CHECK (email LIKE '%@%')
        )
    """)
        conexion.commit()
    
#Fin de la base de datos y conexión

# Definicion clase Alumno

# Usamos @dataclass para simplificar la definición de la clase.
# Esto genera automáticamente:
# - __init__ con los campos declarados
# - __repr__ legible para depuración
# - __eq__ para comparar objetos por valor
# - immutabilidad/opciones extra si se desea en el futuro
#
# Ventajas principales:
# 1. Menos código repetitivo
# 2. Mejora la legibilidad
# 3. Facilita el mantenimiento
# 4. Permite aprovechar type hints de forma natural
#
# from typing import Optional se usa para indicar que un valor puede ser
# de un tipo específico o None. En este caso, id puede ser int o None,
# porque al crear un alumno nuevo todavía no tiene id asignado.
@dataclass
class Alumno:
    nombre: str
    apellido: str
    edad: int
    curso: str
    email: str
    vencimiento_prematricula: date
    prematriculado: bool = False
    matriculado: bool = False
    id: Optional[int] = None

# Fin de la definicion clase Alumno

# Validaciones de datos en alumno para alta /modificacion

def validar_nombre(nombre):

    if not nombre.strip():
        raise ValueError("El nombre es obligatorio")

    if len(nombre.strip()) > 50:
        raise ValueError("El nombre no puede tener más de 50 caracteres")

def validar_apellido(apellido):

    if not apellido.strip():
        raise ValueError("El apellido es obligatorio")

def validar_curso(curso):

    if not curso.strip():
        raise ValueError("El curso es obligatorio")

def validar_email(email):

    email = email.strip()

    if "@" not in email:
        raise ValueError("Email inválido")

def validar_edad(edad):

    if edad < 0:
        raise ValueError("La edad no puede ser negativa")

    if edad < 5 or edad > 120:
        raise ValueError("La edad debe estar entre 5 y 120")
    
def validar_fecha_prematricula(vencimiento_prematricula):

    if not isinstance(vencimiento_prematricula, date):
        raise ValueError("La fecha de vencimiento de prematrícula debe ser una fecha válida")
    if vencimiento_prematricula < date.today():
        raise ValueError("La fecha de vencimiento de prematrícula no puede ser en el pasado")

def validar_alumno_nuevo(alumno):

    validar_nombre(alumno.nombre)
    validar_apellido(alumno.apellido)
    validar_curso(alumno.curso)
    validar_email(alumno.email)
    validar_edad(alumno.edad)
    validar_fecha_prematricula(alumno.vencimiento_prematricula)
    if alumno.id is not None:
        raise ValueError(
            "El ID no debe ser proporcionado, se asignará automáticamente"
        )

def validar_actualizacion(campo, valor):

    if campo == "nombre":
        validar_nombre(valor)
        return valor.strip()

    if campo == "apellido":
        validar_apellido(valor)
        return valor.strip()

    if campo == "curso":
        validar_curso(valor)
        return valor.strip()

    if campo == "email":
        validar_email(valor)
        return valor.strip()

    if campo == "edad":
        if isinstance(valor, str):
            valor = valor.strip()

        try:
            valor = int(valor)
        except (TypeError, ValueError):
            raise ValueError("La edad debe ser un número entero") from None

        validar_edad(valor)
        return valor

    if campo in {"prematriculado", "matriculado"}:
        if isinstance(valor, bool):
            return valor

        if isinstance(valor, str):
            valor_normalizado = valor.strip().lower()

            if valor_normalizado in {"s"}:
                return True

            if valor_normalizado in {"n"}:
                return False

        raise ValueError(
            "El valor debe ser 's' para sí o 'n' para no"
        )

    if campo == "vencimiento_prematricula":
        if isinstance(valor, str):
            try:
                valor = datetime.strptime(valor.strip(), "%d-%m-%Y").date()
            except ValueError:
                raise ValueError("La fecha de vencimiento de prematrícula debe tener formato DD-MM-AAAA") from None
            
            if valor < date.today():
                raise ValueError("La fecha de vencimiento de prematrícula no puede ser en el pasado")

        validar_fecha_prematricula(valor)
        return valor

    raise ValueError("Campo de actualización inválido")

def validar_alumno(alumno):
    validar_alumno_nuevo(alumno)

# Fin validaciones de datos

# Servicios de alta, baja, modificación y consulta de alumnos

def agregar_alumno(alumno):
    validar_alumno_nuevo(alumno)
    try:
        with get_connection() as conexion:
            cursor = conexion.cursor()
            cursor.execute(
                """
                INSERT INTO alumnos
                (nombre, apellido, edad, curso, email, vencimiento_prematricula, prematriculado, matriculado)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    alumno.nombre.strip(),
                    alumno.apellido.strip(),
                    alumno.edad,
                    alumno.curso.strip(),
                    alumno.email.strip(),
                    alumno.vencimiento_prematricula,
                    alumno.prematriculado,
                    alumno.matriculado,
                ),
            )
            conexion.commit()
    except sqlite3.IntegrityError as ex:
        if "alumnos.email" in str(ex):
            raise ValueError("Ya existe un alumno registrado con ese email") from None
        raise ValueError("Error al agregar el alumno a la base de datos") from None
    

# Nota de seguridad: evitar interpolar identificadores en SQL.
# - Los parámetros (`?`) protegen solo los valores, no los nombres de columnas
#   ni fragmentos SQL. Interpolar texto directamente en la consulta puede
#   permitir que un atacante cambie la estructura de la consulta (inyección).
# Mitigación aplicada en esta función:
# 1) Solo usamos columnas definidas en el diccionario `columnas` (whitelist).
# 2) Convertimos `valor` a `int` cuando la columna es `id`.
# 3) Pasamos `valor` siempre como parámetro a `execute`.
def buscar_alumno(campo, valor):
    # Mapeo seguro (whitelist) de columnas: nunca interpolar directamente input del usuario
    columnas = {
        "id": "id",
        "nombre": "nombre",
        "apellido": "apellido",
        "email": "email",
        "curso": "curso",
    }

    if campo not in columnas:
        raise ValueError("Seleccione un campo válido para la búsqueda del alumno")

    col = columnas[campo]

    # Validación adicional: si se busca por id, forzar entero
    if col == "id":
        try:
            valor = int(valor)
            sql = f"SELECT * FROM alumnos WHERE {col} = ?"
            params = (valor,)
        except (TypeError, ValueError):
            raise ValueError("El valor del ID debe ser un numero entero") from None
    else:
        sql = f"SELECT * FROM alumnos WHERE {col} LIKE ?"
        params = (f"%{valor}%",)

    with get_connection() as conexion:
        cursor = conexion.cursor()
        cursor.execute(sql, params)
   
        alumnos_encontrados = cursor.fetchall()

    alumnos = []
    for fila in alumnos_encontrados:
        alumnos.append(_fila_a_alumno(fila))

    return alumnos

def actualizar_alumno(alumno_id, campo, nuevo_valor):

    nuevo_valor = validar_actualizacion(campo, nuevo_valor)

    columnas = {
        "nombre": "nombre",
        "apellido": "apellido",
        "edad": "edad",
        "curso": "curso",
        "email": "email",
        "vencimiento_prematricula": "vencimiento_prematricula",
        "prematriculado": "prematriculado",
        "matriculado": "matriculado"
    }

    col = columnas[campo]

    sql = f"UPDATE alumnos SET {col} = ? WHERE id = ?"

    with get_connection() as conexion:
        cursor = conexion.cursor()
        cursor.execute(sql, (nuevo_valor, alumno_id))
        conexion.commit()

        return cursor.rowcount > 0

def eliminar_alumno(alumno_id):
    sql = "DELETE FROM alumnos WHERE id = ?"

    with get_connection() as conexion:
        cursor = conexion.cursor()
        cursor.execute(sql, (alumno_id,))
        conexion.commit()

        return cursor.rowcount > 0
    
def listado_alumnos():
    with get_connection() as conexion:
        cursor = conexion.cursor()
        cursor.execute("SELECT * FROM alumnos")
        listado_alumnos = cursor.fetchall()

    alumnos = []
    for fila in listado_alumnos:
        alumnos.append(_fila_a_alumno(fila))

    return alumnos

def _fila_a_alumno(fila):
        return Alumno(
            id=fila["id"],
            nombre=fila["nombre"],
            apellido=fila["apellido"],
            edad=fila["edad"],
            curso=fila["curso"],
            email=fila["email"],
            prematriculado=bool(fila["prematriculado"]),
            matriculado=bool(fila["matriculado"]),
            vencimiento_prematricula= date.fromisoformat(fila["vencimiento_prematricula"])
        )


# Fin servicios de alta, baja, modificación y consulta de alumnos

# Main menu and submenus

OPCIONES_MENU_PRINCIPAL = [
    "SISTEMA INSCRIPCION MATRICULA NUEVOS ALUMNOS",
    "",
    "1 - Agregar alumno",
    "2 - Actualizar alumno",
    "3 - Eliminar alumno",
    "4 - Buscar alumno",
    "5 - Listar alumnos",
    "0 - Salir",
]

def mostrar_menu_principal(opcion_seleccionada=None):
    ancho = max(len(opcion) for opcion in OPCIONES_MENU_PRINCIPAL) + 4

    print(f"{Fore.BLUE}+{'=' * ancho}+")
    for indice, opcion in enumerate(OPCIONES_MENU_PRINCIPAL):
        contenido = opcion.center(ancho - 2) if indice == 0 else opcion.ljust(ancho - 2)
        color = Fore.GREEN if opcion.startswith(f"{opcion_seleccionada} -") else Fore.BLUE
        print(f"{color}| {contenido} |")
    print(f"{Fore.BLUE}+{'=' * ancho}+{Style.RESET_ALL}")


def limpiar_pantalla():
    os.system("cls" if os.name == "nt" else "clear")


def volver_al_menu_principal():
    input("\nPresione Enter para volver al menú principal...")
    limpiar_pantalla()
    mostrar_menu_principal()


def solicitar_entero(mensaje, nombre_campo):
    valor = input(mensaje).strip()

    try:
        return int(valor)
    except ValueError:
        raise ValueError(f"{nombre_campo} debe ser un número entero") from None


def alta_alumno_menu():

    print(f"{Fore.YELLOW}\nINGRESO DE NUEVO ALUMNO")
    print(f"{'-' * 30}{Style.RESET_ALL}")

    try:

        nombre = input("Nombre: ")
        apellido = input("Apellido: ")
        edad = solicitar_entero("Edad: ", "La edad")
        curso = input("Curso: ")
        email = input("Email: ")
        prematriculado = solicitar_si_no("¿Está prematriculado? (s/n): ","Prematriculado")
        matriculado = solicitar_si_no("¿Está matriculado? (s/n): ","Matriculado")
        vencimiento_prematricula = solicitar_fecha("Fecha de vencimiento de prematrícula (DD-MM-AAAA): ")

        alumno = Alumno(
        nombre=nombre,
        apellido=apellido,
        edad=edad,
        curso=curso,
        email=email,
        vencimiento_prematricula=vencimiento_prematricula,
        prematriculado=prematriculado,
        matriculado=matriculado)

        agregar_alumno(alumno)
        print("\nAlumno agregado correctamente")

    except ValueError as ex:
        print(f"{Fore.RED}\nError: {ex}{Style.RESET_ALL}")
    except Exception as ex:
        print(f"{Fore.RED}\nOcurrio un error inesperado. Intente nuevamente o contacte con el administrador.{Style.RESET_ALL}")


def actualizar_alumno_menu():

    print(f"{Fore.YELLOW}\nACTUALIZAR DATOS DE ALUMNO")
    print(f"{'-' * 30}{Style.RESET_ALL}")

    try:
        alumno_id = solicitar_entero(
            "Ingrese el ID del alumno a actualizar: ",
            "El ID",
        )

        alumno_encontrado = buscar_alumno("id", alumno_id)

        if not alumno_encontrado:
            print("\nAlumno no encontrado")
            return

        alumno = alumno_encontrado[0]

        print(f"\nDatos actuales del alumno (ID: {alumno.id}):")
        print(f"1 - Nombre: {alumno.nombre}")
        print(f"2 - Apellido: {alumno.apellido}")
        print(f"3 - Edad: {alumno.edad}")
        print(f"4 - Curso: {alumno.curso}")
        print(f"5 - Email: {alumno.email}")
        print(f"6 - Pre Matriculado: {'Sí' if alumno.prematriculado else 'No'}")
        print(f"7 - Matriculado: {'Sí' if alumno.matriculado else 'No'}")
        print(f"8 - Vencimiento Prematrícula: {alumno.vencimiento_prematricula}")

        campo_opcion = input("\nSeleccione el campo a actualizar (1-8): ")

        campos = {
            "1": "nombre",
            "2": "apellido",
            "3": "edad",
            "4": "curso",
            "5": "email",
            "6": "prematriculado",
            "7": "matriculado",
            "8": "vencimiento_prematricula"
        }

        if campo_opcion not in campos:
            print("Debe seleccionar una opción válida para actualizar el alumno")
            return

        campo = campos[campo_opcion]
        nuevo_valor = input("Ingrese el nuevo valor: ").strip()

        if actualizar_alumno(alumno_id, campo, nuevo_valor):
            print("\nAlumno actualizado correctamente")
        else:
            print("\nNo se pudo actualizar el alumno")

    except ValueError as ex:
        print(f"{Fore.RED}\nError: {ex}{Style.RESET_ALL}")
    except Exception as ex:
        print(f"{Fore.RED}\nOcurrio un error inesperado. Intente nuevamente o contacte con el administrador.{Style.RESET_ALL}")


def buscar_alumno_menu():

    print(f"{Fore.YELLOW}\nBUSCAR ALUMNO POR CAMPO")
    print(f"{'-' * 30}{Style.RESET_ALL}")

    try:
        print("1 - ID")
        print("2 - Nombre")
        print("3 - Apellido")
        print("4 - Email")
        print("5 - Curso")

        opcion = input("Seleccione una opción: ")

        campos = {
            "1": "id",
            "2": "nombre",
            "3": "apellido",
            "4": "email",
            "5": "curso"
        }

        if opcion not in campos:
            print("Debe seleccionar una opción válida para la busqueda del alumno")
            return
        
        if campos[opcion] == "id":
            valor = solicitar_entero("Ingrese el ID del alumno a buscar: ", "El ID")
        else:
            valor = input("Ingrese valor a buscar: ")

        alumnos_encontrados = buscar_alumno(
            campos[opcion],
            valor
        )

        if alumnos_encontrados:
            for alumno in alumnos_encontrados:
                print(f"\nID: {alumno.id}")
                print(f"Nombre: {alumno.nombre}")
                print(f"Apellido: {alumno.apellido}")
                print(f"Edad: {alumno.edad}")
                print(f"Curso: {alumno.curso}")
                print(f"Email: {alumno.email}")
        else:
            print("Alumno no encontrado")
    except ValueError as ex:
        print(f"{Fore.RED}\nError: {ex}{Style.RESET_ALL}")
    except Exception as ex:
        print(f"{Fore.RED}\nOcurrio un error inesperado. Intente nuevamente o contacte con el administrador.{Style.RESET_ALL}")


def listado_alumnos_menu():
   
    try:
        print(f"{Fore.YELLOW}\nLISTADO DE ALUMNOS")
        print(f"{'-' * 30}{Style.RESET_ALL}")

        alumnos = listado_alumnos()

        if not alumnos:
            print("\nNo hay alumnos registrados")
            return
        
        for alumno in alumnos:
            fecha_formateada = alumno.vencimiento_prematricula.strftime("%d-%m-%Y")
            print(
                f"ID: {alumno.id} | "
                f"{alumno.nombre} {alumno.apellido} | "
                f"Edad: {alumno.edad} | "
                f"Curso: {alumno.curso} | "
                f"Email: {alumno.email} | "
                f"Prematriculado: {'Sí' if alumno.prematriculado else 'No'} | "
                f"Matriculado: {'Sí' if alumno.matriculado else 'No'} | "
                f"Vencimiento Prematrícula: {fecha_formateada}"
            )

        print(f"{Fore.YELLOW}{'=' * 70}")
        print(f"{'=' * 70}{Style.RESET_ALL}")
    except Exception as ex:
        print(f"{Fore.RED}\nOcurrio un error inesperado. Intente nuevamente o contacte con el administrador.{Style.RESET_ALL}")

def eliminar_alumno_menu():

    print(f"{Fore.YELLOW}\nELIMINAR ALUMNO")
    print(f"{'-' * 30}{Style.RESET_ALL}")

    try:
        alumno_id = solicitar_entero(
            "Ingrese el ID del alumno a eliminar: ",
            "El ID",
        )
        
        if eliminar_alumno(alumno_id):
            print("\nAlumno eliminado correctamente")
        else:
            print("\nAlumno no encontrado")
    except ValueError as ex:
        print(f"{Fore.RED}\nError: {ex}{Style.RESET_ALL}")
    except Exception as ex:
        print(f"{Fore.RED}\nOcurrio un error inesperado. Intente nuevamente o contacte con el administrador.{Style.RESET_ALL}")


def menu_principal():
    limpiar_pantalla()
    mostrar_menu_principal()

    while True:
        opcion = input("Seleccione una opción: ")

        if opcion in {"0", "1", "2", "3", "4", "5"}:
            limpiar_pantalla()
            mostrar_menu_principal(opcion)

        match opcion:

            case "1":
                alta_alumno_menu()
            case "2":
                actualizar_alumno_menu()
            case "3":
                eliminar_alumno_menu()
            case "4":
                buscar_alumno_menu()
            case "5":
                listado_alumnos_menu()
            case "0":
                print("Saliendo del sistema...")
                break

            case _:
                print(f"{Fore.RED}Opción inválida{Style.RESET_ALL}")
                continue

        volver_al_menu_principal()

def solicitar_si_no(mensaje, nombre_campo):
    valor = input(mensaje).strip().lower()

    if valor == "s":
        return True

    if valor == "n":
        return False

    raise ValueError(f"{nombre_campo} debe ser 's' para sí o 'n' para no")


def solicitar_fecha(mensaje):
    valor = input(mensaje).strip()

    try:
        return datetime.strptime(valor, "%d-%m-%Y").date()
    except ValueError:
        raise ValueError(
            "La fecha de vencimiento de prematrícula debe tener formato DD-MM-AAAA"
        ) from None


# Main program

def main():

    try:
        inicializar_bd()
        menu_principal()

    except Exception as ex:
        print(f"{Fore.RED}\nNo fue posible iniciar el sistema.Contacte con el administrador.{Style.RESET_ALL}")
        return
    
    print("Sistema finalizado correctamente")


if __name__ == "__main__":
    main()