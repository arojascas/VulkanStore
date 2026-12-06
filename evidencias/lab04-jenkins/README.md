# Evidencias Lab 04 - Jenkins y primer despliegue

Estado: completado el 2026-12-06.

- [x] 01-pipeline-success.png: build #2 con `Finished: SUCCESS`.
- [x] 02-pipeline-stages.png: etapas Validar, Construir, Publicar, Desplegar y Smoke test.
- [x] 03-url-publica.png: `curl -I http://54.211.164.58/login` responde 200.
- [x] pipeline-console.txt: consola completa del build.
- [x] raw-public-url.txt: cabeceras HTTP de la URL pública.

Jenkins corre en una EC2 Debian con Java 21, Nginx en el puerto 80 y `LabInstanceProfile`.
El pipeline valida el template, construye las imágenes, las publica en ECR, actualiza ECS y prueba el ALB.
