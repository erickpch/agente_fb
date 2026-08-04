# Guia de uso - Agente de programacion de contenido para Facebook

Programa de linea de comandos que, para cada pagina de Facebook que
gestiones, analiza tus metricas anteriores, revisa las imagenes pendientes,
le pide a una IA (OpenAI, Gemini o Anthropic, la que configures) que analice
cada imagen y redacte el copy, arma un calendario de publicacion variable, y
programa las publicaciones directamente en Facebook via la Graph API.

## 1. Requisitos

- Python 3.10+ (se probo con 3.11)
- Una pagina de Facebook con un **Page Access Token** con permiso
  `pages_manage_posts` (y `pages_read_engagement` si en el futuro se agregan
  metricas por API)
- Una API key de al menos un proveedor de IA: OpenAI, Google Gemini o
  Anthropic

## 2. Instalacion

Ya existe un entorno virtual en `.venv/`. Si necesitas recrearlo o instalar
en una maquina nueva:

```
python -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## 3. Configurar el `.env`

El archivo `.env` (en la raiz del proyecto, ya creado a partir de
`.env.example`) tiene 3 bloques:

```
AI_PROVIDER=openai              # openai | gemini | anthropic
OPENAI_API_KEY=...
GEMINI_API_KEY=...
ANTHROPIC_API_KEY=...

MAX_SCHEDULE_DAYS=30            # tope por corrida (maximo real de Meta: 75)

MUNDO_ENIGMA_FB_PAGE_ID=...
MUNDO_ENIGMA_FB_ACCESS_TOKEN=...
```

- Pon la API key **solo** del proveedor que vayas a usar en `AI_PROVIDER`
  (las otras pueden quedar vacias).
- Si al ejecutar el programa falta algun valor (API key, token de una
  pagina), el programa te lo pide por consola en ese momento y lo guarda
  automaticamente en el `.env` para la proxima vez.

## 4. Estructura por pagina

Cada pagina que gestionas es una carpeta dentro de `paginas/`:

```
paginas/
  Mundo Enigma/
    lineamientos.md   <- reglas de contenido de ESTA pagina (tono, tipo de post, etc.)
    imagenes/          <- imagenes pendientes de usar (las vas agregando tu)
    metricas/           <- aqui pegas los exportes de metricas de Facebook
    basurero/            <- aqui caen las imagenes ya usadas/programadas
```

### Agregar una pagina nueva

1. Crea la carpeta `paginas/Nombre De La Pagina/`.
2. Crea dentro `imagenes/`, `metricas/` y `basurero/` (vacias).
3. Copia `paginas/Mundo Enigma/lineamientos.md` como plantilla y llena las
   secciones con las reglas reales de esa pagina.
4. Corre el programa una vez: al no encontrar el Page ID/Token de esa
   pagina en el `.env`, te los va a pedir y los guarda solo.

## 5. Metricas

Descarga el export de metricas de tus publicaciones (Meta Business
Suite/Insights, formato CSV o Excel) y coloca el archivo tal cual dentro de
`paginas/<Pagina>/metricas/`. El programa detecta automaticamente columnas
como fecha, hora, alcance, interacciones, comentarios y tipo de contenido
(en español o ingles) para calcular:

- Mejores horas y dias historicos (segun interaccion)
- Promedio de publicaciones por dia
- Temas/tipos de contenido con mejor desempeno

Si no hay archivos de metricas todavia, el programa usa un patron por
defecto (mediodia, tarde y noche, priorizando fin de semana) y avisa que lo
esta haciendo.

## 6. Imagenes

Pon las imagenes candidatas (jpg, jpeg, png, webp, gif) dentro de
`imagenes/`. No hace falta que todas se usen: la IA puede descartar una
imagen si no encaja con los lineamientos, y en ese caso se queda en
`imagenes/` sin tocarse. Las que si se usan y se programan con exito se
mueven a `basurero/` automaticamente.

## 7. Ejecutar el programa

### Opcion A: interfaz grafica (recomendada para uso diario)

```
.venv\Scripts\python.exe gui.py
```

Abre una ventana simple (Tkinter, sin dependencias extra) donde puedes:

- Elegir la pagina desde un desplegable.
- Subir imagenes en bulk con el boton "Subir imagenes..." (copia lo que
  selecciones directamente a `paginas/<Pagina>/imagenes/`).
- Presionar "Iniciar agente" para correr `main.py` sin salir de la
  ventana: su salida se muestra en vivo y puedes responder sus preguntas
  (fecha de inicio, confirmacion "si/no" antes de tocar Facebook, etc.)
  desde la caja de texto de abajo. La GUI no salta ni automatiza esa
  confirmacion: solo te ahorra abrir una terminal aparte.

### Opcion B: linea de comandos

```
.venv\Scripts\python.exe main.py
```

El flujo es:

1. Si hay mas de una pagina, elige cual trabajar.
2. El programa valida el token de Facebook de esa pagina.
3. Lee `lineamientos.md` y analiza las metricas disponibles.
4. Te pregunta desde que fecha (`YYYY-MM-DD`) iniciar la programacion
   (enter = manana).
5. Analiza cada imagen con la IA configurada: decide si es usable y, si lo
   es, redacta el copy.
6. Arma el calendario (cantidad variable de posts por dia, minimo 1,
   horarios variables, priorizando los mejores dias/horas segun las
   metricas), hasta agotar imagenes o llegar al tope de dias configurado.
7. **Te muestra el plan completo (imagen, fecha, hora, copy) y pide
   confirmacion antes de tocar Facebook.**
8. Si confirmas, programa cada publicacion (no publicada, con
   `scheduled_publish_time`) via la Graph API y mueve la imagen usada a
   `basurero/`. Si algo falla para una imagen puntual, esa imagen se queda
   en `imagenes/` para reintentar despues.

Si respondes "no" en la confirmacion, no se llama a Facebook ni se mueve
ninguna imagen.

## 8. Limites importantes de la API de Meta

- Una publicacion programada debe quedar entre **10 minutos** y **75 dias**
  en el futuro. Si pones `MAX_SCHEDULE_DAYS` mas alto, el programa lo
  recorta a 75 automaticamente.
- El Page Access Token debe tener el permiso `pages_manage_posts`.

## 9. Problemas comunes

- **"Falta ... en .env"**: falta una API key o token; el programa te la
  pide la primera vez que corres sin ella.
- **Error al validar el token**: el Page Access Token vencio o no tiene
  permisos sobre esa pagina; genera uno nuevo y reemplazalo en el `.env`.
- **"Ninguna imagen fue considerada usable"**: revisa `lineamientos.md`, es
  posible que sea demasiado restrictivo para las imagenes actuales.
- **No hay imagenes disponibles**: agrega imagenes a `imagenes/` (recuerda
  que las ya usadas se movieron a `basurero/`).


# obtencion del token permanente
Invoke-RestMethod "https://graph.facebook.com/v19.0/oauth/access_token?grant_type=fb_exchange_token&client_id=APP_ID&client_secret=APP_SECRET_NUEVO&fb_exchange_token=TOKEN_CORTO"

Eso te devuelve un access_token de usuario válido por 60 días. Con ese, corré esto para obtener el Page Access Token que no expira:

Invoke-RestMethod "https://graph.facebook.com/v19.0/TU_PAGE_ID?fields=access_token&access_token=EL_TOKEN_LARGO_DEL_PASO_ANTERIOR"