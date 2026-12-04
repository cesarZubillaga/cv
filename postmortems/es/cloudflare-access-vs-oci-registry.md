# Una página de login SSO servida como imagen de contenedor

*[English](../cloudflare-access-vs-oci-registry.md)*

**Fecha:** 18–19 de octubre de 2026 · **Impacto:** la automatización de imágenes se paró en silencio; el escaneo de imágenes, roto

## Resumen

El servidor Git autoalojado hace también de registro OCI, detrás de un Cloudflare Tunnel
con Access delante. Access responde a `/v2/` —la raíz de la API del registro— con un 302 a
su página de login, incluso a las peticiones que salen de dentro del clúster. El image
reflector de Flux, por tanto, no veía ningún tag y dejó de actualizar los despliegues, sin
reportar un error evidente. Trivy, tirando de las mismas imágenes, fallaba con un error de
parseo cuyo primer carácter lo delataba todo.

## Los dos síntomas

Flux se quedó callado. No hubo ningún `UNAUTHORIZED`, que es lo que un comentario
desactualizado del repositorio me había hecho esperar; la reconciliación simplemente dejó
de producir tags nuevos.

Trivy fue más ruidoso, y más informativo:

```
unable to get the image ID: invalid character '<' looking for beginning of value
```

Ese `<` es el ángulo de apertura del HTML de la página de login de Access. El escáner pidió
un manifiesto JSON y le dieron una página web.

## Qué estaba mal en realidad

Un bypass de Access por rutas añadido el día anterior había abierto `api/actions`,
`api/actions_pipeline` e `info/refs` — las rutas que necesitan los runners de CI y `git`.
No incluía `/v2/`, así que todo cliente de registro seguía aterrizando en la redirección al
login.

## Resolución

En lugar de ampliar la política de Access, el camino de descarga se sacó del hostname
público:

- **Para Flux:** una entrada `hostAliases` aplicada **solo al pod del
  image-reflector-controller**, que resuelve el hostname público a la IP interna del
  controlador de ingress, por HTTP plano (de ahí `insecure: true`).
- **Para Trivy:** escanear a través del nombre de servicio interno del registro con
  `--insecure` y una credencial — los paquetes de un repositorio privado no se leen de
  forma anónima.

El detalle que hace funcionar la primera solución: **el servidor Git deriva el `realm` de
su desafío de autenticación de la cabecera `Host` de la petición, no de su URL raíz
configurada.** Así que el segundo salto del baile del token — `/v2/token` — sigue también
el alias. Si hubiera usado la URL raíz configurada, el cliente habría salido rebotado otra
vez al hostname público y a la página de login.

El nombre tiene que seguir siendo el público, porque es la cadena escrita en los
manifiestos, y porque la credencial del registro está ligada a ese host exacto — las
librerías de pull no hacen equivalencias de hostname, y un desajuste aparece como
`UNAUTHORIZED`.

## Qué cambié después

- **Esto afecta a todo lo que descarga por el hostname público**, no solo a Flux. Me fui a
  buscar a los demás clientes en vez de declararlo resuelto cuando Flux se recuperó.
- **`hostAliases` toma direcciones, no nombres.** Si la IP de clúster del controlador de
  ingress cambia algún día, esto se rompe con `no such host`, así que la comprobación de
  eso está escrita al lado del parche.
- **Un proxy que autentica delante de una API para máquinas es un cable trampa.** Las
  personas ven una página de login y entran; las máquinas ven HTML donde debería haber
  JSON y reportan algo que suena a corrupción de datos.
