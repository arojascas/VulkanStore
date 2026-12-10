# Lab 05: CloudFormation create, delete y recreate

## Objetivo

Demostrar el ciclo completo de un stack de CloudFormation: crear, destruir y volver a crear, con tiempos registrados y evidencia de cada estado.

## Stack de prueba

Se usó un stack independiente llamado `vulkanstore-lab05` para no destruir la demo `vulkanstore-demo` ni perder sus datos. El stack crea un bucket S3 privado y un tema SNS, ambos con etiquetas del curso y del proyecto.

Plantilla: `lab05-stack.yaml`.

| Recurso | Configuración |
|---|---|
| Bucket S3 | Nombre `vulkanstore-lab05-922140362944-us-east-1`, bloqueo público, SSE-S3 y etiquetas |
| Tema SNS | `vulkanstore-lab05-topic` |
| Salidas | `BucketName`, `TopicArn` y `StackName` |

## Tiempos registrados

| Operación | Inicio (UTC) | Fin (UTC) | Duración |
|---|---|---|---:|
| Crear | 2026-12-10 08:41:25 | 2026-12-10 08:41:57 | **32 s** |
| Eliminar | 2026-12-10 08:41:59 | 2026-12-10 08:43:01 | **62 s** |
| Recrear | 2026-12-10 08:43:01 | 2026-12-10 08:43:33 | **32 s** |

Los tiempos salen de `date +%s` antes y después de cada `aws cloudformation wait`. La salida está en `raw-lab05.txt` y la captura en `01-terminal-tiempos.png`.

## Procedimiento

1. Crear el stack con `aws cloudformation create-stack` y esperar `stack-create-complete`.
2. Verificar `CREATE_COMPLETE` y las salidas del stack.
3. Eliminar con `aws cloudformation delete-stack` y esperar `stack-delete-complete`.
4. Volver a crear con el mismo template y los mismos parámetros.
5. Verificar de nuevo `CREATE_COMPLETE`.
6. Eliminar el stack de prueba al terminar.

## Evidencia

- `01-terminal-tiempos.png`: salida de la terminal con los tres tiempos.
- `02-stack-recreate-complete.png`: lista de stacks con `vulkanstore-lab05` en `CREATE_COMPLETE` después de recrearlo.
- `03-stack-detalle-recreate.png`: detalle del stack recreado, estado `CREATE_COMPLETE` y descripción.
- `05-limpieza.png`: lista de stacks sin `vulkanstore-lab05` después de la limpieza.
- `lab05-stack.yaml`: plantilla usada.
- `raw-lab05.txt`: transcripción de tiempos y resultado.

## Limpieza

El stack `vulkanstore-lab05` se eliminó al terminar. La demo `vulkanstore-demo` no se tocó.

## Resultado

| Criterio | Resultado |
|---|---|
| Creación | Cumple, 32 s |
| Destrucción | Cumple, 62 s |
| Recreación | Cumple, 32 s |
| Stack final | `CREATE_COMPLETE` antes de la limpieza |
| Demo intacta | Sí, el stack de la tienda no se modificó |
