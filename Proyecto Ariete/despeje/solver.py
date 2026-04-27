# despeje/solver.py - VERSIÓN OPTIMIZADA (con todas las mejoras)
# ====================================================================
# - Sin placeholders, sin regex de multiplicación (solo implicit_multiplication_application)
# - parse_expr blindado con global_dict controlado (acceso a SymPy)
# - Cache de parsing para mejorar rendimiento
# - Detección de funciones mal escritas (sinx, cosx, etc.) con error claro
# - Validación real de dominio: sqrt, log, división por cero
# - Selección inteligente de soluciones (reales, positivas sin evalf() en simbólicas)
# - Mensajes de error específicos (sin solución, infinitas, dominio inválido)
# - Optimización de simplify (comparación directa primero)
# - Validación pre-solve de ecuaciones triviales
# - Soporte para asin, acos, atan
# - Historial limitado, exportación LaTeX, menú interactivo
# ====================================================================

import re
import json
import os
from datetime import datetime

import sympy as sp
from sympy import Eq, solve, latex, pi, E, asin, acos, atan
from sympy.parsing.sympy_parser import (
    parse_expr,
    standard_transformations,
    implicit_multiplication_application,
)

# ==================== CONFIGURACIÓN ====================
VARIABLES_RESERVADAS = {"gamma", "beta", "alpha"}
FUNCIONES = {
    'sqrt': sp.sqrt, 'sin': sp.sin, 'cos': sp.cos, 'tan': sp.tan,
    'log': sp.log, 'ln': sp.log, 'exp': sp.exp,
    'asin': asin, 'acos': acos, 'atan': atan,
}
transformations = standard_transformations + (implicit_multiplication_application,)
HISTORY_FILE = "historial_despejes.json"
MAX_HISTORIAL = 100
PARSE_CACHE = {}  # Cache de parsing (ecuación -> (Eq, simbolos))


# ==================== FUNCIONES AUXILIARES ====================
def verificar_reservadas(ecuacion: str) -> None:
    for var in VARIABLES_RESERVADAS:
        if re.search(rf'\b{re.escape(var)}\b', ecuacion.lower()):
            print(f"\n⚠️  Variable reservada detectada: {var}")
            print(f"   Sugerencia: usa {var}_ en su lugar (ej: gamma_)")


def detectar_funcion_mal_escrita(eq_str: str) -> None:
    """Detecta patrones como 'sinx', 'cosx', etc. Lanza error claro."""
    funciones_nombres = list(FUNCIONES.keys())
    patron = r'\b(' + '|'.join(re.escape(f) for f in funciones_nombres) + r')(?=[a-zA-Z_])'
    coincidencias = re.findall(patron, eq_str)
    if coincidencias:
        func = coincidencias[0]
        raise ValueError(
            f"Entrada inválida: '{func}' seguido de letra sin paréntesis. "
            f"¿Quisiste escribir '{func}(...)'?"
        )


def obtener_variables_originales(eq_str: str) -> list[str]:
    tokens = re.findall(r'[a-zA-Z_]\w*', eq_str)
    variables = set()
    for t in tokens:
        if t in FUNCIONES or t in VARIABLES_RESERVADAS or t == 'pi':
            continue
        variables.add(t)
    return sorted(variables)


def seleccionar_solucion(soluciones, prefer_real=True, prefer_positive=False):
    """Selecciona la mejor solución sin usar evalf() en expresiones simbólicas."""
    if not soluciones:
        return None
    candidatas = soluciones
    if prefer_real:
        reales = [s for s in candidatas if s.is_real is True]
        if reales:
            candidatas = reales
    if prefer_positive and candidatas:
        positivas = []
        for s in candidatas:
            if s.is_real is True:
                if len(s.free_symbols) == 0:
                    if s.evalf() > 0:
                        positivas.append(s)
                else:
                    positivas.append(s)
        if positivas:
            candidatas = positivas
    return candidatas[0]


def validar_dominio(expr, subs_dict) -> tuple[bool, str]:
    """Valida dominio real: sqrt de negativo, log de no positivo, división por cero."""
    expr_subs = expr.subs(subs_dict)
    for sub in expr_subs.atoms(sp.sqrt):
        arg = sub.args[0]
        if arg.is_number and arg < 0:
            return False, f"Raíz cuadrada de número negativo: sqrt({arg})"
    for sub in expr_subs.atoms(sp.log):
        arg = sub.args[0]
        if arg.is_number and arg <= 0:
            return False, f"Logaritmo de número no positivo: log({arg})"
    try:
        expr_subs.evalf()
    except ZeroDivisionError:
        return False, "División por cero"
    except Exception:
        pass
    return True, None


def validar_ecuacion_trivial(equation: Eq) -> None:
    """Lanza error si la ecuación es identidad o inconsistente antes de solve."""
    diff = sp.simplify(equation.lhs - equation.rhs)
    if diff == 0:
        raise ValueError("La ecuación es una identidad (infinitas soluciones)")
    if diff.is_constant() and diff != 0:
        raise ValueError("La ecuación es inconsistente (no tiene solución)")


# ==================== PARSING PRINCIPAL (CON CACHE) ====================
def parsear_ecuacion_completa(eq_str: str) -> tuple[Eq, dict]:
    original = eq_str.strip()
    if '=' not in original:
        raise ValueError("La ecuación debe contener '='")
    
    if original in PARSE_CACHE:
        return PARSE_CACHE[original]
    
    detectar_funcion_mal_escrita(original)
    verificar_reservadas(original)

    eq_procesada = original.replace('^', '**')
    left_str, right_str = eq_procesada.split('=', 1)
    left_str, right_str = left_str.strip(), right_str.strip()

    variables = obtener_variables_originales(original)
    simbolos = {v: sp.Symbol(v) for v in variables}
    simbolos.update(FUNCIONES)
    simbolos['pi'] = pi
    simbolos['e'] = E

    # Espacio de nombres global seguro para parse_expr
    # Se copia el __dict__ de sympy y se eliminan los builtins para evitar riesgos
    GLOBALS = sp.__dict__.copy()
    GLOBALS.pop('__builtins__', None)

    lhs = parse_expr(left_str, local_dict=simbolos, global_dict=GLOBALS, transformations=transformations)
    rhs = parse_expr(right_str, local_dict=simbolos, global_dict=GLOBALS, transformations=transformations)
    equation = Eq(lhs, rhs)

    PARSE_CACHE[original] = (equation, simbolos)
    return equation, simbolos


# ==================== VALIDACIÓN DE RESULTADOS NUMÉRICOS ====================
def es_resultado_invalido(resultado) -> tuple[bool, str]:
    if resultado is None:
        return True, "Resultado nulo"
    if resultado == sp.zoo:
        return True, "División por cero (compleja)"
    if resultado == sp.oo:
        return True, "Resultado infinito"
    if resultado == -sp.oo:
        return True, "Resultado infinito negativo"
    if resultado == sp.nan:
        return True, "Resultado NaN"
    try:
        if hasattr(resultado, 'is_finite') and resultado.is_finite is False:
            return True, "Resultado no finito"
    except Exception:
        pass
    return False, ""


# ==================== MODO LIBRERÍA ====================
def resolver_despeje(eq_str: str, var_str: str, valores: dict[str, float] | None = None) -> dict:
    try:
        equation, simbolos = parsear_ecuacion_completa(eq_str)
        if var_str not in simbolos:
            raise ValueError(f"Variable '{var_str}' no encontrada en la ecuación")
        var = simbolos[var_str]

        lhs, rhs = equation.lhs, equation.rhs
        if lhs == var:
            solutions_expr = [rhs]
        elif rhs == var:
            solutions_expr = [lhs]
        else:
            if sp.simplify(lhs - var) == 0:
                solutions_expr = [rhs]
            elif sp.simplify(rhs - var) == 0:
                solutions_expr = [lhs]
            else:
                validar_ecuacion_trivial(equation)
                solutions_dict = solve(equation, var, dict=True)
                if not solutions_dict:
                    raise ValueError("La ecuación no tiene solución (inconsistente)")
                if solutions_dict == [{}]:
                    raise ValueError("La ecuación es una identidad (infinitas soluciones)")
                solutions_expr = [sol[var] for sol in solutions_dict]
                try:
                    solutions_expr = sorted(
                        solutions_expr,
                        key=lambda x: (not x.is_real,
                                       x.evalf() if x.is_real and len(x.free_symbols) == 0 else 0)
                    )
                except Exception:
                    pass

        chosen = seleccionar_solucion(solutions_expr, prefer_real=True, prefer_positive=True)
        if chosen is None:
            chosen = solutions_expr[0]

        soluciones_analiticas = [str(expr) for expr in solutions_expr]

        resultado_numerico = None
        error_matematico = False
        mensaje_error = None
        es_complejo = False

        if valores is not None:
            try:
                subs_dict = {simbolos[k]: v for k, v in valores.items() if k in simbolos}
                valido, msg_dom = validar_dominio(chosen, subs_dict)
                if not valido:
                    error_matematico = True
                    mensaje_error = f"Dominio inválido: {msg_dom}"
                else:
                    raw = chosen.subs(subs_dict).evalf()
                    invalido, msg_inv = es_resultado_invalido(raw)
                    if invalido:
                        error_matematico = True
                        mensaje_error = msg_inv
                    elif raw.is_real:
                        resultado_numerico = float(raw)
                    else:
                        es_complejo = True
                        mensaje_error = "El resultado es un número complejo"
            except ZeroDivisionError:
                error_matematico = True
                mensaje_error = "División por cero"
            except Exception as e:
                error_matematico = True
                mensaje_error = f"Error numérico: {str(e)}"

        return {
            "exito": not error_matematico,
            "ecuacion": eq_str,
            "variable": var_str,
            "soluciones_analiticas": soluciones_analiticas,
            "num_soluciones": len(solutions_expr),
            "solucion_elegida": f"{var_str} = {str(chosen)}",
            "latex_ecuacion": latex(equation),
            "latex_solucion": latex(chosen),
            "resultado_numerico": resultado_numerico,
            "error_matematico": error_matematico,
            "mensaje_error": mensaje_error if error_matematico else None,
            "es_complejo": es_complejo
        }
    except Exception as e:
        return {"exito": False, "error": str(e), "error_matematico": False}


# ==================== HISTORIAL ====================
def cargar_historial() -> list[dict]:
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return []
    return []


def guardar_en_historial(registro: dict) -> None:
    historial = cargar_historial()
    historial.append(registro)
    if len(historial) > MAX_HISTORIAL:
        historial = historial[-MAX_HISTORIAL:]
    try:
        with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
            json.dump(historial, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"⚠️  No se pudo guardar historial: {e}")


def mostrar_historial() -> None:
    historial = cargar_historial()
    if not historial:
        print("📭 No hay registros en el historial todavía.")
        return
    print("\n" + "="*70)
    print("📖 HISTORIAL DE DESPEJES (últimos 10)")
    print("="*70)
    for i, reg in enumerate(historial[-10:], 1):
        ts = reg["timestamp"][:19].replace("T", " ")
        if reg.get('error_matematico', False):
            print(f"{i:2d}. [{ts}]  {reg['ecuacion_original']:<25} → ❌ {reg.get('mensaje_error', 'División por cero')}")
        elif reg.get('resultado_numerico') is not None:
            print(f"{i:2d}. [{ts}]  {reg['ecuacion_original']:<25} → {reg['variable_despejada']} = {reg['resultado_numerico']:.4f}")
        else:
            print(f"{i:2d}. [{ts}]  {reg['ecuacion_original']:<25} → {reg['variable_despejada']} = {reg.get('solucion_elegida', '—')}")


# ==================== EXPORTACIÓN LaTeX ====================
def exportar_a_latex(eq_str: str, var_str: str, chosen: sp.Expr, equation: Eq, resultado: float | None = None, es_multiple: bool = False, soluciones: list = None) -> None:
    try:
        tex_content = rf"""\documentclass{{article}}
\usepackage{{amsmath}}
\usepackage[utf8]{{inputenc}}
\usepackage{{spanish}}
\begin{{document}}

\title{{Solución Algebraica - Proyecto Ariete}}
\author{{Motor de Despeje}}
\maketitle

\section{{Ecuación original}}
\[ {latex(equation)} \]

\section{{Solución analítica}}
"""
        if es_multiple and soluciones and len(soluciones) > 1:
            tex_content += r"\begin{align*}" + "\n"
            for i, sol in enumerate(soluciones, 1):
                tex_content += rf"    {var_str}_{i} &= {latex(sol)} \\" + "\n"
            tex_content += r"\end{align*}" + "\n"
        else:
            tex_content += rf"\[ {var_str} = {latex(chosen)} \]" + "\n"

        if resultado is not None:
            tex_content += rf"""
\section{{Resultado numérico}}
\[ {var_str} = {resultado:.6f} \]

"""
        tex_content += r"\end{document}"

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"despeje_{timestamp}.tex"
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(tex_content)
        print(f"✅ Archivo LaTeX generado: {filename}")
    except Exception as e:
        print(f"❌ Error al generar LaTeX: {e}")


# ==================== MENÚ INTERACTIVO (CONSOLA) ====================
def safe_float_input(prompt: str) -> float:
    while True:
        try:
            return float(input(prompt).strip())
        except ValueError:
            print("❌ Entrada inválida. Ingresa un número.")


def menu_despeje_algebraico():
    print("\n" + "="*70)
    print(" "*15 + "MOTOR DE DESPEJE ALGEBRAICO - Proyecto Ariete")
    print("="*70)
    print("⚠️  El sistema distingue mayúsculas/minúsculas")
    print("    Multiplicación implícita: 2x, a b, 2(a+b), etc.")
    print("    Funciones: sin, cos, tan, log, ln, exp, sqrt, asin, acos, atan")

    while True:
        print("\n--- Ingrese la ecuación completa ---")
        eq_str = input("Ecuación: ").strip()
        if not eq_str:
            print("❌ La ecuación no puede estar vacía")
            continue

        var_str = input("Variable a despejar: ").strip()

        try:
            equation, simbolos = parsear_ecuacion_completa(eq_str)
            if var_str not in simbolos:
                print(f"❌ Variable '{var_str}' no encontrada")
                continue

            var = simbolos[var_str]
            lhs, rhs = equation.lhs, equation.rhs

            if lhs == var:
                solutions_expr = [rhs]
                print("\n✅ Variable ya estaba despejada")
            elif rhs == var:
                solutions_expr = [lhs]
                print("\n✅ Variable ya estaba despejada")
            elif sp.simplify(lhs - var) == 0:
                solutions_expr = [rhs]
                print("\n✅ Variable ya estaba despejada (tras simplificación)")
            elif sp.simplify(rhs - var) == 0:
                solutions_expr = [lhs]
                print("\n✅ Variable ya estaba despejada (tras simplificación)")
            else:
                validar_ecuacion_trivial(equation)
                sols = solve(equation, var, dict=True)
                if not sols:
                    print("❌ La ecuación no tiene solución (inconsistente)")
                    continue
                if sols == [{}]:
                    print("❌ La ecuación es una identidad (infinitas soluciones)")
                    continue
                solutions_expr = [s[var] for s in sols]
                try:
                    solutions_expr.sort(key=lambda x: (not x.is_real, x.evalf() if x.is_real and len(x.free_symbols)==0 else 0))
                except:
                    pass
                print("\n✅ SOLUCIONES ANALÍTICAS:")
                for i, expr in enumerate(solutions_expr, 1):
                    print(f"   {i}. {var} = {sp.pretty(expr)}")

            if len(solutions_expr) > 1:
                print("\n📌 Múltiples soluciones encontradas.")
                try:
                    sel = int(input(f"Elige la solución (1-{len(solutions_expr)}): ")) - 1
                    if 0 <= sel < len(solutions_expr):
                        chosen = solutions_expr[sel]
                    else:
                        chosen = seleccionar_solucion(solutions_expr, prefer_real=True, prefer_positive=True)
                        if chosen is None:
                            chosen = solutions_expr[0]
                        print(f"Usando solución por defecto (mejor según criterios): {chosen}")
                except:
                    chosen = seleccionar_solucion(solutions_expr, prefer_real=True, prefer_positive=True)
                    if chosen is None:
                        chosen = solutions_expr[0]
                    print(f"Usando solución por defecto: {chosen}")
            else:
                chosen = solutions_expr[0]

            remaining = list(chosen.free_symbols)
            if remaining:
                print("\n🔢 Ingresa valores numéricos:")
                vals = {}
                for sym in remaining:
                    vals[sym] = safe_float_input(f"   {sym} = ")
                try:
                    valido, msg = validar_dominio(chosen, vals)
                    if not valido:
                        print(f"\n❌ ERROR MATEMÁTICO: {msg}")
                        resultado_num = None
                    else:
                        raw = chosen.subs(vals).evalf()
                        invalido, msg_inv = es_resultado_invalido(raw)
                        if invalido:
                            print(f"\n❌ ERROR MATEMÁTICO: {msg_inv}")
                            resultado_num = None
                        else:
                            if raw.is_real:
                                resultado_num = float(raw)
                                print(f"\n✅ RESULTADO: {var} = {resultado_num:.6f}")
                            else:
                                resultado_num = None
                                print(f"\n✅ RESULTADO SIMBÓLICO: {var} = {raw}")
                except Exception as e:
                    print(f"\n❌ Error en evaluación: {e}")
                    resultado_num = None
            else:
                resultado_num = float(chosen.evalf())
                print(f"\n✅ RESULTADO CONSTANTE: {var} = {resultado_num}")

            guardar_en_historial({
                "timestamp": datetime.now().isoformat(),
                "ecuacion_original": eq_str,
                "variable_despejada": var_str,
                "solucion_elegida": str(chosen),
                "resultado_numerico": resultado_num,
                "error_matematico": False
            })

            print("\n¿Qué deseas hacer?")
            print("1. Exportar a LaTeX")
            print("2. Ver historial")
            print("3. Continuar")
            op = input("Opción (1/2/3): ").strip()
            if op == "1":
                exportar_a_latex(eq_str, var_str, chosen, equation, resultado_num, len(solutions_expr) > 1, solutions_expr)
            elif op == "2":
                mostrar_historial()

        except Exception as e:
            print(f"❌ Error: {e}")

        while True:
            cont = input("\n¿Otro despeje? (1=Sí / 2=No): ").strip()
            if cont in ("1", "2"):
                break
            print("Solo 1 o 2")
        if cont == "2":
            print("👋 Hasta luego.")
            break


if __name__ == "__main__":
    menu_despeje_algebraico()