# Como agregar una pagina nueva

Sigue estos pasos cada vez que quieras que el agente maneje una pagina de
Facebook adicional.

## 1. Crea la carpeta de la pagina

Dentro de `paginas/`, crea una carpeta con el nombre de la pagina (puede
llevar espacios y tildes, el programa lo normaliza solo). Ejemplo:

```
paginas/
  Nombre De Tu Pagina/
```

Adentro crea estas 3 subcarpetas vacias:

```
paginas/Nombre De Tu Pagina/imagenes/
paginas/Nombre De Tu Pagina/metricas/
paginas/Nombre De Tu Pagina/basurero/
```

## 2. Crea los lineamientos de contenido

Copia `paginas/Mundo Enigma/lineamientos.md` como plantilla dentro de la
carpeta nueva (`paginas/Nombre De Tu Pagina/lineamientos.md`) y llena cada
seccion con la informacion real de esa pagina:

- **Tipo de contenido**: que tipo de imagenes/temas publica
- **Tono y voz**: como le habla la pagina a su audiencia
- **Estructura del copy**: como debe redactarse el texto (largo, preguntas,
  emojis, llamados a la accion)
- **Reglas y cosas a evitar**: palabras o temas prohibidos, formato no
  permitido
- **Hashtags / firma habitual**: si aplica

Este archivo es lo que la IA lee para redactar el copy de cada publicacion,
asi que entre mas especifico, mejores resultados.

## 3. Consigue el Page ID y el Page Access Token

Necesitas, para esta pagina especifica:

- **Page ID**: el identificador numerico de la pagina
- **Page Access Token**: un token con permiso `pages_manage_posts` sobre
  esa pagina

## 4. Registra las credenciales

Tienes dos formas, elige la que prefieras:

**Opcion A - dejar que el programa te las pida:**
No hagas nada mas. La primera vez que ejecutes `main.py` y elijas esta
pagina, si faltan sus credenciales el programa te las va a pedir por
consola y las guarda solo en tu `.env`.

**Opcion B - pegarlas tu mismo en `.env`:**
Abre el archivo `.env` de la raiz del proyecto y agrega (al final) dos
lineas nuevas con el prefijo derivado del nombre de la carpeta: mayusculas,
sin tildes, y cualquier caracter que no sea letra/numero se vuelve `_`.

Ejemplo para la carpeta `Nombre De Tu Pagina`:

```
NOMBRE_DE_TU_PAGINA_FB_PAGE_ID=1234567890
NOMBRE_DE_TU_PAGINA_FB_ACCESS_TOKEN=EAAG...
```

> Si tienes dudas de como queda el prefijo para el nombre exacto de tu
> carpeta, puedes preguntarselo al programa: corre
> `.venv\Scripts\python.exe -c "import config; print(config.sanitize_prefix('Nombre De Tu Pagina'))"`

## 5. Agrega imagenes

Copia las imagenes candidatas (jpg, jpeg, png, webp o gif) dentro de
`paginas/Nombre De Tu Pagina/imagenes/`. No es necesario ordenarlas ni
nombrarlas de forma especial.

## 6. (Opcional pero recomendado) Agrega metricas

Si ya tienes publicaciones previas en esa pagina, descarga el export de
metricas (Meta Business Suite/Insights, CSV o Excel) y colocalo dentro de
`paginas/Nombre De Tu Pagina/metricas/`. Si no tienes metricas todavia, no
pasa nada: el programa usa un patron por defecto hasta que existan.

## 7. Verifica que quedo completo

Checklist antes de ejecutar:

- [ ] `paginas/Nombre De Tu Pagina/lineamientos.md` existe y esta lleno
- [ ] `paginas/Nombre De Tu Pagina/imagenes/` tiene al menos 1 imagen
- [ ] El Page ID y Access Token estan en `.env` (o los vas a pegar cuando
      el programa te los pida)
- [ ] (opcional) `paginas/Nombre De Tu Pagina/metricas/` tiene algun export

Con eso, la pagina ya aparecera como opcion la proxima vez que corras
`main.py`. Para los pasos de ejecucion, revisa `EJECUTAR.md`.
