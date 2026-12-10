# FinOps: costos de diciembre 2026 (corte al 10)

## Fuente de los datos

La cuenta de AWS Academy no permite ver facturas ni el desglose por servicio en Cost Explorer. La página `Facturas` responde con `Necesita permisos` y `ce:ListCostAllocationTags` devuelve `AccessDenied`. Por eso el costo parcial se toma del widget `Costo y uso` de la consola y del presupuesto de AWS Academy.

- Cuenta: `922140362944`.
- Región: `us-east-1`.
- Fecha de corte: 2026-12-10.
- Costo parcial del mes en curso: **USD 9.14**.
- Previsión de fin de mes: **USD 13.04**.
- Presupuesto del laboratorio: **USD 21 de 50** consumidos.

Las capturas `01-consola-costos.png` y `02-presupuesto-academy.png` respaldan estos valores. El costo es de toda la cuenta, no solo de VulkanStore: incluye las EC2 de los laboratorios y otros recursos del entorno de Academy, como `TallerAgentesIA` y `devops-tf-los-fuertes-k3s`.

La API de Cost Explorer de la cuenta miembro devuelve importes cercanos a cero y una previsión de USD 3.90. La consola muestra USD 13.04. La diferencia viene de cómo Academy consolida la facturación en la cuenta principal. Para este informe se usa el widget visible de la consola y se aclara que no es un desglose por servicio.

## Comparación con la estimación

| Concepto | USD/mes | Fuente |
|---|---:|---|
| Estimación de la demo con 10 GB y 200 h | 18.99 | `docs/costos.md` |
| Estimación con 20 GB y 200 h | 20.14 | `docs/costos.md` |
| Calculator con ALB 24/7 | 32.11 | `evidencias/lab01-costos/README.md` |
| Costo parcial del mes en curso | 9.14 | Consola AWS, corte 2026-12-10 |
| Previsión de fin de mes | 13.04 | Consola AWS |

La previsión de **USD 13.04** queda **USD 5.95 por debajo** de la estimación de 18.99. La diferencia se explica por tres razones:

1. El stack se desplegó el 2026-12-06, no el día 1. La estimación supone 200 horas de ALB y RDS; el mes en curso acumula menos horas.
2. La estimación incluye dos EC2 durante 200 horas. Las instancias de laboratorio no han estado encendidas todo el mes.
3. El cálculo de 18.99 usa 200 horas de ALB. El ALB se cobra por hora mientras existe, sin pausa. Si el stack se deja 730 horas, el costo sube a 32.11, como muestra el Calculator.

El presupuesto de Academy (**USD 21 de 50**) es un acumulado del laboratorio y no se debe confundir con el costo mensual. Aun así, deja margen suficiente para el video y la regresión final.

## Optimizaciones aplicadas

1. No se usa NAT Gateway. Las tasks salen por IP pública y los Security Groups limitan la entrada.
2. No se usa CloudFront en la demo. El frontend se sirve desde ECS.
3. RDS usa 10 GB, el mínimo de la plantilla, no los 20 GB del Calculator.
4. CloudWatch conserva logs siete días.
5. El stack se crea y se borra con CloudFormation. No queda encendido entre sesiones.
6. Quedan por apagar las dos EC2 de laboratorio cuando terminen las capturas. Son `t3.micro` y su costo es bajo, pero no deben quedar encendidas sin uso. Al cierre siguen encendidas para la demo.

## Optimizaciones programadas para el cierre

1. Borrar el stack `vulkanstore-demo` después del video y la regresión final. Es la acción de mayor ahorro porque elimina ALB, RDS, ECS y CloudWatch.
2. Borrar el snapshot `vulkanstore-postgres-backup-20261209-2137` cuando termine la sustentación. Ocupa 10 GB y cuesta cerca de USD 0.95 al mes.
3. Vaciar el bucket S3 antes de borrar el stack para evitar errores de CloudFormation.
4. Revisar que no queden instancias EC2 de otros proyectos encendidas.

## Referencia

PR: [#24](https://github.com/arojascas/VulkanStore/pull/24).

## Lectura para el presupuesto

Con el ritmo actual, diciembre cerraría en **USD 13.04**, por debajo del objetivo de **USD 20**. Si el stack se dejara todo el mes con el ALB activo, el escenario del Calculator sube a **USD 32.11** y supera el presupuesto. La conclusión operativa es la misma: el stack debe borrarse al terminar cada sesión.
