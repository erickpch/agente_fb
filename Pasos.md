# Como ejecutar el programa correctamente

## 1. Verifica antes de correrlo

- [ ] Ya agregaste al menos una pagina (ver `AGREGAR_PAGINA.md`)
- [ ] Esa pagina tiene imagenes dentro de su carpeta `imagenes/`
- [ ] Tienes al menos una API key de IA configurada en `.env`
      (`AI_PROVIDER` + su key correspondiente)
- [ ] El entorno virtual `.venv` ya esta creado (si no, ver seccion 5)

## 2. Ejecuta el programa

Desde la carpeta raiz del proyecto (`agentes automatas/`), corre:

```
.venv\Scripts\python.exe main.py
```

## 3. Que va a pasar, paso a paso

1. **Elegir pagina**: si tienes mas de una configurada, te muestra una
   lista numerada; escribe el numero de la que quieres trabajar en esta
   corrida.

2. **Validacion del token**: el programa confirma con Facebook que el
   token de esa pagina es valido. Si falla aqui, revisa que el
   Page Access Token no haya vencido y tenga permiso `pages_manage_posts`.

3. **Analisis de metricas**: lee lo que haya en `metricas/` y te muestra un
   resumen del patron detectado (mejores horas, mejores dias, promedio de
   publicaciones por dia, temas que mejor funcionan). Si no hay metricas,
   te avisa que esta usando valores por defecto.

4. **Fecha de inicio**: te pregunta desde que fecha empezar a programar.
   - Formato: `YYYY-MM-DD` (ejemplo: `2026-08-10`)
   - Si solo presionas Enter, usa el dia de manana automaticamente.

5. **Analisis de imagenes con IA**: recorre cada imagen de `imagenes/` una
   por una. Para cada una veras si fue marcada como **usable** (se va a
   programar) o **descartada** (se queda intacta en `imagenes/`, no se
   toca ni se cuenta para esta corrida).

6. **Plan propuesto**: te muestra la lista completa de publicaciones que
   se van a programar, con fecha, hora, nombre del archivo y un adelanto
   del copy. Revisala con calma antes de seguir — esto todavia no publico
   nada.

7. **Confirmacion**: te pregunta `Confirmas programar estas publicaciones
   en Facebook? (si/no)`.
   - Si respondes **no** (o cualquier cosa distinta de si/s/y/yes): se
     cancela todo, no se llama a Facebook, ninguna imagen se mueve.
   - Si respondes **si**: recien ahi el programa empieza a llamar a la
     Graph API.

8. **Programacion real**: por cada publicacion, el programa la crea en
   Facebook como publicacion **programada (no publicada todavia)** y, si
   sale bien, mueve esa imagen a `basurero/`. Si una publicacion puntual
   falla, esa imagen se queda en `imagenes/` para la proxima corrida y el
   resto del plan sigue intentandose.

9. **Resumen final**: te dice cuantas de las publicaciones del plan se
   programaron con exito.

## 4. Despues de ejecutar

- Entra a Meta Business Suite / la pagina de Facebook para verificar que
  las publicaciones programadas aparezcan correctamente.
- Las imagenes que se usaron estan ahora en `basurero/`; puedes borrarlas
  manualmente cuando quieras liberar espacio, el programa ya no las vuelve
  a tocar.
- Las imagenes descartadas por la IA o que fallaron al programar siguen en
  `imagenes/`, listas para la proxima corrida.

## 5. Si necesitas recrear el entorno virtual

Solo la primera vez, o si borraste `.venv`:

```
python -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## 6. Problemas comunes al ejecutar

| Sintoma | Causa probable | Solucion |
|---|---|---|
| `Falta OPENAI_API_KEY ...` | No hay key configurada para el proveedor elegido | Pegala en `.env` o dejala vacia para que te la pida el programa |
| Error al validar el token | Token vencido o sin permisos | Genera un Page Access Token nuevo con `pages_manage_posts` |
| `Ninguna imagen fue considerada usable` | Los lineamientos son muy restrictivos o no aplican a esas imagenes | Revisa/ajusta `lineamientos.md` de esa pagina |
| `No hay imagenes disponibles` | La carpeta `imagenes/` esta vacia | Agrega imagenes nuevas (las usadas ya estan en `basurero/`) |
| `La hora programada ... debe ser al menos 10 minutos en el futuro` | Elegiste una fecha de inicio que ya paso o es "ahora mismo" | Usa una fecha de inicio de manana en adelante |
| `... supera el maximo de 75 dias` | `MAX_SCHEDULE_DAYS` en `.env` es mayor al limite real de Meta | El programa lo recorta solo a 75, es un aviso informativo |
