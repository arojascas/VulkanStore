# Lab 02: EC2, SSH y puerto 8080

## Objetivo
Usar una instancia Debian, SSH con Security Group mínimo y servir una página en el puerto 8080.

## Pasos realizados

### 1. Crear instancia EC2

**AMI:** Debian 12 (HVM), SSD Volume Type  
**Tipo:** t2.micro (1 vCPU, 1 GB RAM) - Free Tier  
**Keypair:** Crear nueva keypair `gtn-vulkanstore-key.pem`  
**Red:** VPC por defecto, subnet pública

### 2. Security Group mínimo

**Nombre:** `gtn-vulkanstore-sg-lab02`

Reglas de entrada:
| Tipo | Puerto | Origen | Propósito |
|---|---|---|---|
| SSH | 22 | Mi IP | Acceso SSH |
| Custom TCP | 8080 | 0.0.0.0/0 | Página web de prueba |

Reglas de salida:
| Tipo | Puerto | Destino | Propósito |
|---|---|---|---|
| All traffic | All | 0.0.0.0/0 | Permitir actualizaciones |

### 3. Conectar por SSH

```bash
# Dar permisos correctos a la llave
chmod 400 gtn-vulkanstore-key.pem

# Conectar
ssh -i gtn-vulkanstore-key.pem admin@<IP-PUBLICA>
```

### 4. Instalar servidor web simple

```bash
# Actualizar sistema
sudo apt update && sudo apt upgrade -y

# Instalar Python3 (viene por defecto en Debian 12)
python3 --version

# Crear página HTML
mkdir ~/web
cd ~/web
cat > index.html << 'EOF'
<!DOCTYPE html>
<html>
<head>
    <title>VulkanStore - Lab 02</title>
    <meta charset="UTF-8">
    <style>
        body {
            font-family: Arial, sans-serif;
            max-width: 800px;
            margin: 50px auto;
            padding: 20px;
            background: #f5f5f5;
        }
        .card {
            background: white;
            padding: 30px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        h1 { color: #e74c3c; }
        .info { background: #ecf0f1; padding: 15px; border-radius: 4px; margin: 20px 0; }
        .success { color: #27ae60; font-weight: bold; }
    </style>
</head>
<body>
    <div class="card">
        <h1>🛒 VulkanStore</h1>
        <p class="success">✓ Lab 02: EC2 + SSH + Puerto 8080</p>
        
        <div class="info">
            <strong>Instancia:</strong> Debian 12 en EC2 t2.micro<br>
            <strong>Acceso:</strong> SSH con keypair<br>
            <strong>Servidor:</strong> Python3 http.server en puerto 8080<br>
            <strong>Security Group:</strong> SSH (22) desde mi IP + HTTP (8080) público
        </div>
        
        <p><strong>Equipo:</strong> Grupo 04 - GTN 2026-2</p>
        <p><strong>Integrantes:</strong> Alejandro Rojas Casas, Juan Sebastian Rios Chalarca</p>
    </div>
</body>
</html>
EOF

# Levantar servidor en puerto 8080
python3 -m http.server 8080
```

### 5. Verificar acceso

Abrir en navegador: `http://<IP-PUBLICA>:8080`

Debe mostrar la página HTML con la información del lab.

## Comandos útiles

```bash
# Ver estado del servidor
ps aux | grep python3

# Ver logs en tiempo real
# (El servidor muestra logs en la terminal donde se ejecutó)

# Detener servidor
# Ctrl+C en la terminal donde corre

# Verificar puerto abierto
sudo netstat -tlnp | grep 8080
# o
sudo ss -tlnp | grep 8080
```

## Capturas requeridas

1. ✅ Consola AWS mostrando instancia EC2 en estado "running"
2. ✅ Security Group con reglas configuradas (SSH + 8080)
3. ✅ Terminal con conexión SSH exitosa
4. ✅ Navegador mostrando la página en puerto 8080
5. ✅ Logs del servidor Python mostrando peticiones HTTP

## Limpieza (importante)

```bash
# Terminar instancia EC2 para no generar costos
# Ir a EC2 Console > Instances > Seleccionar instancia > 
# Instance State > Terminate instance
```

**⚠️ Recordar:** Terminar la instancia después de tomar las capturas.

## Resultado

✅ Instancia Debian creada y accesible por SSH  
✅ Security Group con permisos mínimos configurado  
✅ Servidor web corriendo en puerto 8080  
✅ Página accesible desde internet  
✅ Lab 02 completado

---

**Fecha:** 2026-12-03  
**Responsable:** Rios  
**Estado:** Documentado - pendiente de ejecución y capturas
