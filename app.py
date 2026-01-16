from flask import Flask, render_template, request, redirect, url_for, flash
from pymongo import MongoClient
from bson.objectid import ObjectId

app = Flask(__name__)
app.secret_key = "clave_secreta_super_segura"  # Para mensajes flash

# -----------------------------
# CONFIGURACIÓN MONGODB
# -----------------------------

MONGO_URI = "mongodb+srv://Roberto:Udla@clusterudla01.zejdoyh.mongodb.net/"


client = MongoClient(MONGO_URI)
db = client["catequesis_db"]         
catequizados_col = db["catequizandos"]   

# -----------------------------
# RUTA DE INICIO
# -----------------------------

@app.route("/")
def index():
    """
    Página de inicio. Muestra menú sencillo hacia
    registro, listado y reportes.
    """
    return render_template("index.html")


# -----------------------------
# GESTIÓN DE CATEQUIZADOS
# -----------------------------

@app.route("/catequizados")
def listar_catequizados():
    """
    Listado general de catequizados.
    """
    catequizados = list(catequizados_col.find())
    return render_template("catequizados_list.html", catequizados=catequizados)


@app.route("/catequizados/nuevo", methods=["GET", "POST"])
def nuevo_catequizado():
    """
    Registro de un nuevo catequizado.
    """
    if request.method == "POST":
        nombres = request.form.get("nombres")
        apellidos = request.form.get("apellidos")
        edad = request.form.get("edad")
        grupo = request.form.get("grupo")
        sacramentos = request.form.getlist("sacramentos")  # checkboxes
        estado_pago = request.form.get("estado_pago")

        if not nombres or not apellidos:
            flash("Los nombres y apellidos son obligatorios.", "error")
            return redirect(url_for("nuevo_catequizado"))

        documento = {
            "nombres": nombres,
            "apellidos": apellidos,
            "edad": int(edad) if edad else None,
            "grupo": grupo,
            "sacramentos": sacramentos,
            "estado_pago": estado_pago  # "PENDIENTE" o "CANCELADO"
        }

        catequizados_col.insert_one(documento)
        flash("Catequizado registrado correctamente.", "success")
        return redirect(url_for("listar_catequizados"))

    return render_template("catequizados_form.html")


@app.route("/catequizados/editar/<id>", methods=["GET", "POST"])
def editar_catequizado(id):
    catequizado = catequizados_col.find_one({"_id": ObjectId(id)})

    if not catequizado:
        flash("Catequizado no encontrado.", "error")
        return redirect(url_for("listar_catequizados"))

    if request.method == "POST":
        nombres = request.form.get("nombres")
        apellidos = request.form.get("apellidos")
        edad = request.form.get("edad")
        grupo = request.form.get("grupo")
        sacramentos = request.form.getlist("sacramentos")
        estado_pago = request.form.get("estado_pago")

        catequizados_col.update_one(
            {"_id": ObjectId(id)},
            {
                "$set": {
                    "nombres": nombres,
                    "apellidos": apellidos,
                    "edad": int(edad) if edad else None,
                    "grupo": grupo,
                    "sacramentos": sacramentos,
                    "estado_pago": estado_pago
                }
            }
        )
        flash("Catequizado actualizado correctamente.", "success")
        return redirect(url_for("listar_catequizados"))

    return render_template("catequizados_form.html", catequizado=catequizado)


@app.route("/catequizados/eliminar/<id>", methods=["POST"])
def eliminar_catequizado(id):
    catequizados_col.delete_one({"_id": ObjectId(id)})
    flash("Catequizado eliminado correctamente.", "success")
    return redirect(url_for("listar_catequizados"))


# -----------------------------
# PRINCIPALES CONSULTAS / REPORTES
# -----------------------------

@app.route("/reportes", methods=["GET", "POST"])
def reportes():
    """
    Página para mostrar consultas principales del sistema.
    Ejemplos:
    - Catequizados por grupo.
    - Catequizados con pago pendiente.
    - Conteo de catequizados por grupo.
    """
    resultado = None
    tipo_reporte = None

    if request.method == "POST":
        tipo_reporte = request.form.get("tipo_reporte")

        if tipo_reporte == "por_grupo":
            grupo = request.form.get("grupo")
            resultado = list(catequizados_col.find({"grupo": grupo}))

        elif tipo_reporte == "pendientes_pago":
            resultado = list(catequizados_col.find({"estado_pago": "PENDIENTE"}))

        elif tipo_reporte == "conteo_por_grupo":
            pipeline = [
                {"$group": {"_id": "$grupo", "total": {"$sum": 1}}},
                {"$sort": {"total": -1}}
            ]
            resultado = list(catequizados_col.aggregate(pipeline))

    return render_template(
        "reportes.html",
        resultado=resultado,
        tipo_reporte=tipo_reporte
    )


if __name__ == "__main__":
    app.run(debug=True)
