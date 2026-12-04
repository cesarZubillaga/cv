# 422 reinicios por un solo carácter

*[English](../k3s-eviction-loop.md)*

**Fecha:** 13 de octubre de 2026 · **Duración:** ~6 horas · **Impacto:** plano de control caído, cargas de trabajo intactas

## Resumen

Un umbral de presión de disco que había añadido a la configuración del kubelet usaba `=`
donde el kubelet espera `<`. El kubelet se negó a parsear el flag y salió, k3s pidió
apagarse, systemd lo reinició, y el ciclo se repitió 422 veces a lo largo de seis horas
antes de que me diera cuenta. Las aplicaciones del nodo siguieron sirviendo tráfico todo
ese tiempo, que es precisamente por lo que tardé tanto en verlo.

## Contexto

El nodo es un clúster k3s de un solo servidor sobre un disco de 457 GB que había llegado
al 95% de ocupación. Los umbrales de desalojo por defecto del kubelet son porcentajes, así
que un 5% de ese disco significaba reservar unos 23 GB sin ninguna buena razón. Los
sustituí por valores absolutos en `/etc/rancher/k3s/config.yaml`:

```yaml
kubelet-arg:
  - "eviction-hard=nodefs.available=5Gi,imagefs.available=5Gi"   # mal
```

## Qué pasó en realidad

`eviction-hard` es el único flag del kubelet que separa cada par con un operador de
comparación, no con un signo de igual. La forma correcta es:

```yaml
kubelet-arg:
  - "eviction-hard=nodefs.available<5Gi,imagefs.available<5Gi"   # bien
```

Con `=`, el kubelet falla al parsear el flag — `malformed pair, expect string<string` — y
no llega ni al punto de arrancar. k3s lo trata como una condición fatal y pide apagarse;
la política de reinicio de systemd lo devuelve directo al mismo fallo.

La trampa es que los ajustes vecinos del mismo fichero usan la convención opuesta:
`eviction-minimum-reclaim` sí lleva `=`, y los valores de `image-gc-*-threshold` son
escalares pelados. El fichero se lee como internamente coherente, así que revisarlo a ojo
no detecta el error.

## Por qué era difícil de ver

El plano de datos sobrevive al plano de control. Los pods ya planificados en el nodo
siguen corriendo, el ingress sigue enrutando y la interfaz web sigue respondiendo. Todas
las comprobaciones a las que echaría mano normalmente — cargar la web, ¿está arriba? —
salían en verde. El clúster estaba muerto y el producto, perfecto.

El segundo problema era `systemctl status k3s`: en un bucle de reinicio la unidad alterna
entre `activating` y `active`, y mirarla en el momento equivocado parece sana. Solo un
`is-active` devolviendo `activating`, o el contador de reinicios avanzando, dicen la verdad.

## Resolución

Corregir el operador, reiniciar la unidad, confirmar que el kubelet se registra.
Comprobaciones que de verdad distinguen el fallo:

```bash
systemctl is-active k3s                              # tiene que ser 'active', no 'activating'
journalctl -u k3s | grep "malformed pair"            # el error de parseo, si sigue ahí
kubectl get nodes                                    # el plano de control ha vuelto de verdad
```

## Qué cambié después

- **No tocar los argumentos del kubelet sin comprobar `is-active` a continuación.** La
  edición parece correcta porque el fichero se guarda; el fallo está una capa más abajo.
- **No diagnosticar un clúster a través de la URL de la aplicación.** Una página en verde
  demuestra que el plano de datos vive y no dice nada del plano de control. Ahora compruebo
  el nodo y el apiserver de forma explícita.
- **Escribir la sintaxis, no solo el razonamiento.** El fichero de configuración tenía un
  comentario largo explicando *por qué* los umbrales eran absolutos, que es justo lo que
  hacía que la línea equivocada pareciese deliberada y correcta. Ahora recoge también la
  regla del operador.
