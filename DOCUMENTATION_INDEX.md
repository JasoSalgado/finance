# 📚 Índice de Documentación - Finance App

Bienvenido a la documentación completa de Finance App. Este archivo te guía a través de toda la documentación disponible.

## 🗂️ Estructura de Documentación

```
📖 Documentación
├── README.md                    ← EMPIEZA AQUÍ
├── API_DOCUMENTATION.md         ← Referencia de endpoints
├── ARCHITECTURE.md              ← Diseño técnico y patrones
├── DEPLOYMENT_GUIDE.md          ← Setup, deployment y troubleshooting
└── DOCUMENTATION_INDEX.md       ← Este archivo
```

---

## 📖 README.md - Visión General del Proyecto

**Ideal para**: Nuevos desarrolladores, product managers, stakeholders

**Contiene**:
- ✅ Descripción general del proyecto
- ✅ Características principales
- ✅ Estructura de carpetas
- ✅ Explicación de todos los modelos de datos
- ✅ Descripción de cada aplicación
- ✅ Stack tecnológico y dependencias
- ✅ Instalación paso a paso
- ✅ Flujo típico de uso
- ✅ Endpoints principales
- ✅ Seguridad y buenas prácticas
- ✅ Guía de testing
- ✅ Cálculos y fórmulas
- ✅ Troubleshooting básico
- ✅ Próximas mejoras

**Lee primero si**: Acabas de llegar al proyecto

---

## 🔌 API_DOCUMENTATION.md - Referencia Completa de API

**Ideal para**: Desarrolladores frontend, integradores, QA testers

**Contiene**:
- ✅ Tabla de contenidos completa
- ✅ Sistema de autenticación
- ✅ Endpoints de usuarios (registro, login, perfil)
- ✅ Endpoints de dashboard
- ✅ Endpoints de ingresos (CRUD)
- ✅ Endpoints de gastos (CRUD)
- ✅ Endpoints de inversiones Bitcoin
- ✅ Endpoints de metas financieras
- ✅ Respuestas y códigos de error
- ✅ Cookie de sesión y CSRF
- ✅ Ejemplos con cURL

**Lee si**: Necesitas integrar el backend, hacer testing de API, o desarrollar frontend

**Referencia rápida por sección**:
- Autenticación: [Link](API_DOCUMENTATION.md#autenticación)
- Usuario: [Link](API_DOCUMENTATION.md#usuarios)
- Dashboard: [Link](API_DOCUMENTATION.md#dashboard)
- Ingresos: [Link](API_DOCUMENTATION.md#ingresos)
- Gastos: [Link](API_DOCUMENTATION.md#gastos)
- Bitcoin: [Link](API_DOCUMENTATION.md#inversiones-bitcoin)
- Metas: [Link](API_DOCUMENTATION.md#metas-financieras)
- Errores: [Link](API_DOCUMENTATION.md#códigos-de-error)

---

## 🏗️ ARCHITECTURE.md - Arquitectura Técnica

**Ideal para**: Arquitectos de software, tech leads, desarrolladores senior

**Contiene**:
- ✅ Visión general de la arquitectura (diagrama)
- ✅ Stack tecnológico detallado
- ✅ Flujo de datos (ejemplos paso a paso)
- ✅ Patrones de diseño implementados
- ✅ Estructura MTV de Django
- ✅ Service layer pattern
- ✅ Transacciones ACID
- ✅ Caching strategy
- ✅ Defensive programming
- ✅ Guía para nuevos desarrolladores
- ✅ Comandos Django útiles
- ✅ Debugging techniques
- ✅ Estructura de nueva feature (ejemplo)
- ✅ Testing y calidad
- ✅ Performance y optimización
- ✅ Code review checklist

**Lee si**: Necesitas entender la arquitectura, agregar nuevas features, u optimizar performance

**Secciones clave**:
- Patrones de diseño: [Link](ARCHITECTURE.md#patrones-de-diseño)
- Guía para nuevos devs: [Link](ARCHITECTURE.md#guía-para-nuevos-desarrolladores)
- Testing: [Link](ARCHITECTURE.md#testing-y-calidad)
- Performance: [Link](ARCHITECTURE.md#performance-y-optimización)

---

## 🚀 DEPLOYMENT_GUIDE.md - Guía de Deployment y Mantenimiento

**Ideal para**: DevOps, SysAdmins, release managers, operaciones

**Contiene**:
- ✅ Tareas de mantenimiento regular (diario, semanal, mensual)
- ✅ Pre-deployment checklist
- ✅ Deployment con Gunicorn
- ✅ Configuración de Nginx como reverse proxy
- ✅ SSL con Let's Encrypt
- ✅ Health check endpoints
- ✅ Monitoreo y alertas
- ✅ Integración con Sentry
- ✅ Troubleshooting común (15+ escenarios)
- ✅ Plan de recuperación de desastres
- ✅ Backup y restauración
- ✅ Automatización con Celery
- ✅ Tareas programadas (cron)

**Lee si**: Necesitas deployar a producción, mantener el servidor, o resolver problemas

**Troubleshooting rápido**: [Link](DEPLOYMENT_GUIDE.md#troubleshooting-común)
**Backup/Restore**: [Link](DEPLOYMENT_GUIDE.md#backup-y-restauración)

---

## 🗺️ Mapa de Navegación Rápida

### Por Rol

#### 👨‍💼 Product Manager / Stakeholder
1. Read "Features" in [README.md](README.md#features)
2. Review "Tech Stack" in [README.md](README.md#tech-stack)
3. Check "Deployment" in [README.md](README.md#deployment--railway)

#### 👨‍💻 Frontend Developer
1. Lee [API_DOCUMENTATION.md](API_DOCUMENTATION.md) completo
2. Consulta ejemplos de cURL para testing
3. Referencia: [Códigos de Error](API_DOCUMENTATION.md#códigos-de-error)

#### 🔧 Backend Developer (Junior)
1. Lee [README.md](README.md) (modelos y estructuras)
2. Sigue [ARCHITECTURE.md - Guía para Nuevos Dev](ARCHITECTURE.md#guía-para-nuevos-desarrolladores)
3. Implementa features siguiendo [Estructura de Nueva Feature](ARCHITECTURE.md#estructura-de-una-nueva-feature)
4. Escribe tests: [Testing Guide](ARCHITECTURE.md#testing-y-calidad)

#### 👨‍🔬 Backend Developer (Senior)
1. Lee [ARCHITECTURE.md](ARCHITECTURE.md) completo
2. Revisa [Patrones de Diseño](ARCHITECTURE.md#patrones-de-diseño)
3. Optimiza con [Performance Guide](ARCHITECTURE.md#performance-y-optimización)
4. Code review: [Checklist](ARCHITECTURE.md#checklist-de-code-review)

#### 🚀 DevOps / SysAdmin
1. Lee [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) completo
2. Setup con [Deployment con Gunicorn](DEPLOYMENT_GUIDE.md#deployment-con-gunicorn)
3. Nginx con [Configurar Nginx](DEPLOYMENT_GUIDE.md#configurar-nginx-reverse-proxy)
4. Monitoreo: [Monitoring](DEPLOYMENT_GUIDE.md#monitoreo-y-alertas)

#### 🆘 Support / Troubleshooting
1. [Troubleshooting Común](DEPLOYMENT_GUIDE.md#troubleshooting-común) en DEPLOYMENT_GUIDE.md
2. [Troubleshooting Básico](README.md#troubleshooting) en README.md
3. [Recuperación de Desastres](DEPLOYMENT_GUIDE.md#recuperación-de-desastres)

---

### Por Tarea

#### Quiero... Instalar y correr el proyecto localmente
📍 [README.md - Instalación y Configuración](README.md#local-development)

#### Quiero... Entender la estructura de datos
📍 [README.md - Modelos de Datos](README.md#data-models)

#### Quiero... Revisar todos los endpoints disponibles
📍 [API_DOCUMENTATION.md - Endpoints](API_DOCUMENTATION.md#ingresos)

#### Quiero... Integrar Bitcoin
📍 [README.md - App Inversiones](README.md#project-structure)
📍 [API_DOCUMENTATION.md - Bitcoin](API_DOCUMENTATION.md#inversiones-bitcoin)

#### Quiero... Agregar una nueva feature
📍 [ARCHITECTURE.md - Nueva Feature](ARCHITECTURE.md#estructura-de-una-nueva-feature)

#### Quiero... Entender el flujo de datos
📍 [ARCHITECTURE.md - Flujo de Datos](ARCHITECTURE.md#flujo-de-datos)

#### Quiero... Optimizar performance
📍 [ARCHITECTURE.md - Performance](ARCHITECTURE.md#performance-y-optimización)

#### Quiero... Escribir tests
📍 [ARCHITECTURE.md - Testing](ARCHITECTURE.md#testing-y-calidad)

#### Quiero... Hacer deploy a producción
📍 [DEPLOYMENT_GUIDE.md - Deployment](DEPLOYMENT_GUIDE.md#deployment-a-producción)

#### Quiero... Configurar monitoreo y alertas
📍 [DEPLOYMENT_GUIDE.md - Monitoreo](DEPLOYMENT_GUIDE.md#monitoreo-y-alertas)

#### Quiero... Hacer backup y restauración
📍 [DEPLOYMENT_GUIDE.md - Backup](DEPLOYMENT_GUIDE.md#backup-y-restauración)

#### Tengo un problema en...
- **Instalación**: [README.md - Troubleshooting](README.md#troubleshooting)
- **API**: [API_DOCUMENTATION.md - Errores](API_DOCUMENTATION.md#códigos-de-error)
- **Desarrollo**: [ARCHITECTURE.md - Debugging](ARCHITECTURE.md#debugging)
- **Producción**: [DEPLOYMENT_GUIDE.md - Troubleshooting](DEPLOYMENT_GUIDE.md#troubleshooting-común)

---

## 📊 Cuadro Comparativo de Documentos

| Documento | Público | Técnico | Referencia | Tutorial |
|-----------|---------|---------|-----------|----------|
| README.md | ✅ | ⭐⭐⭐ | ✅ | ✅ |
| API_DOCUMENTATION.md | ✅ | ⭐⭐⭐ | ✅ | |
| ARCHITECTURE.md | | ⭐⭐⭐⭐ | ✅ | ✅ |
| DEPLOYMENT_GUIDE.md | | ⭐⭐⭐⭐ | ✅ | ✅ |

---

## 🔍 Búsqueda Rápida de Temas

### Seguridad
- Autenticación: [API_DOCUMENTATION.md#autenticación](API_DOCUMENTATION.md#autenticación)
- CSRF y Cookies: [API_DOCUMENTATION.md#autenticación-y-seguridad](API_DOCUMENTATION.md#autenticación-y-seguridad)
- Buenas prácticas: [README.md#security](README.md#🔒-seguridad-y-buenas-prácticas)

### Base de Datos
- Diseño: [README.md#modelos-de-datos](README.md#data-models)
- Queries: [ARCHITECTURE.md#query-optimization](ARCHITECTURE.md#query-optimization)
- Transacciones: [ARCHITECTURE.md#transactionsacid-pattern](ARCHITECTURE.md#transactionsacid-pattern)
- Backup: [DEPLOYMENT_GUIDE.md#backup-y-restauración](DEPLOYMENT_GUIDE.md#backup-y-restauración)

### Cálculos Financieros
- ROI Bitcoin: [README.md#calculosfonórmulas-clave](README.md#key-formulas)
- Servicios: [README.md#key-formulas](README.md#key-formulas)

### Tests
- Unit Tests: [ARCHITECTURE.md#testing-y-calidad](ARCHITECTURE.md#testing-y-calidad)
- Coverage: [ARCHITECTURE.md#ejecutar-tests-con-coverage](ARCHITECTURE.md#ejecutar-tests-con-coverage)

### Performance
- Caching: [ARCHITECTURE.md#caching-strategies](ARCHITECTURE.md#caching-strategies)
- Queries: [ARCHITECTURE.md#query-optimization](ARCHITECTURE.md#query-optimization)
- Indexes: [ARCHITECTURE.md#database-indexes](ARCHITECTURE.md#database-indexes)

### Deployment
- Instalación: [README.md#local-development](README.md#local-development)
- Producción: [DEPLOYMENT_GUIDE.md#deployment-a-producción](DEPLOYMENT_GUIDE.md#deployment-a-producción)
- Monitoreo: [DEPLOYMENT_GUIDE.md#monitoreo-y-alertas](DEPLOYMENT_GUIDE.md#monitoreo-y-alertas)

### Troubleshooting
- Problemas generales: [README.md#troubleshooting](README.md#troubleshooting)
- Problemas BD: [DEPLOYMENT_GUIDE.md#error-could-not-translate-host-name-postgres-to-address](DEPLOYMENT_GUIDE.md#error-could-not-translate-host-name-postgres-to-address)
- Problemas app: [DEPLOYMENT_GUIDE.md#error-modulenotounderror-no-module-named-django](DEPLOYMENT_GUIDE.md#error-modulenotounderror-no-module-named-django)

---

## 📞 Preguntas Frecuentes

### "¿Por dónde empiezo?"
→ Si es tu primer día: [README.md](README.md) + [ARCHITECTURE.md#guía-para-nuevos-desarrolladores](ARCHITECTURE.md#guía-para-nuevos-desarrolladores)

### "¿Cómo agrego una nueva feature?"
→ [ARCHITECTURE.md#estructura-de-una-nueva-feature](ARCHITECTURE.md#estructura-de-una-nueva-feature)

### "¿Cómo hago deploy?"
→ [DEPLOYMENT_GUIDE.md#deployment-a-producción](DEPLOYMENT_GUIDE.md#deployment-a-producción)

### "¿Cuál es el modelo de datos?"
→ [README.md#data-models](README.md#data-models)

### "¿Qué endpoints disponibles hay?"
→ [API_DOCUMENTATION.md#ingresos](API_DOCUMENTATION.md#ingresos)

### "Tengo un error, ¿cómo lo resuelvo?"
→ [DEPLOYMENT_GUIDE.md#troubleshooting-común](DEPLOYMENT_GUIDE.md#troubleshooting-común)

### "¿Cómo escribo tests?"
→ [ARCHITECTURE.md#testing-y-calidad](ARCHITECTURE.md#testing-y-calidad)

### "¿Cómo optimizo performance?"
→ [ARCHITECTURE.md#performance-y-optimización](ARCHITECTURE.md#performance-y-optimización)

---

## 📋 Checklist de Lectura Recomendada

### Para Nuevo Desarrollador (Primera Semana)
- [ ] README.md (Visión general)
- [ ] API_DOCUMENTATION.md (Referencia de endpoints)
- [ ] ARCHITECTURE.md - Guía para Nuevos Desarrolladores
- [ ] Instalar y correr localmente (README.md)
- [ ] Explorar código del proyecto
- [ ] Hacer un cambio pequeño y hacer commit

### Para Code Review
- [ ] ARCHITECTURE.md - Patrones de Diseño
- [ ] ARCHITECTURE.md - Checklist de Code Review
- [ ] README.md - Buenas Prácticas
- [ ] Tests: [ARCHITECTURE.md](#testing-y-calidad)

### Para Release a Producción
- [ ] DEPLOYMENT_GUIDE.md - Pre-Deployment Checklist
- [ ] DEPLOYMENT_GUIDE.md - Deployment con Gunicorn
- [ ] DEPLOYMENT_GUIDE.md - Nginx
- [ ] DEPLOYMENT_GUIDE.md - Monitoreo

### Para Incident Response
- [ ] DEPLOYMENT_GUIDE.md - Troubleshooting Común
- [ ] DEPLOYMENT_GUIDE.md - Recuperación de Desastres
- [ ] Logs y debugging: ARCHITECTURE.md

---

## 🔗 Enlaces Internos Principales

**Estructura del Proyecto**:
- [Carpetas y Archivos](README.md#-arquitectura-y-estructura-del-proyecto)

**Explicación de Apps**:
- [Users](README.md#project-structure)
- [Dashboard](README.md#project-structure)
- [Income](README.md#project-structure)
- [Expenses](README.md#project-structure)
- [Investments](README.md#project-structure)
- [Goals](README.md#project-structure)

**Modelos ORM**:
- [User Model](README.md#data-models)
- [Income Model](README.md#data-models)
- [Expense Model](README.md#data-models)
- [Bitcoin Models](README.md#data-models)
- [Goal Models](README.md#data-models)

---

## 📈 Mapa de Dependencias

```
README.md (punto de partida)
├── Para Frontend Dev → API_DOCUMENTATION.md
├── Para Backend Dev Junior → ARCHITECTURE.md (sección Nuevos Dev)
├── Para Backend Dev Senior → ARCHITECTURE.md (todo)
├── Para DevOps → DEPLOYMENT_GUIDE.md
└── Para Troubleshooting → DEPLOYMENT_GUIDE.md (Troubleshooting)
```

---

## ⚠️ Notas Importantes

1. **Seguridad**: Nunca commitear `.env` o credenciales. Ver [README.md#environment-variables](README.md#environment-variables)

2. **Database**: Siempre hacer backup antes de migrar. Ver [DEPLOYMENT_GUIDE.md#backup-manual](DEPLOYMENT_GUIDE.md#backup-manual)

3. **Testing**: Escribir tests para cada feature nueva. Ver [ARCHITECTURE.md#testing-y-calidad](ARCHITECTURE.md#testing-y-calidad)

4. **Performance**: Usar select_related/prefetch_related en queries complejas. Ver [ARCHITECTURE.md#query-optimization](ARCHITECTURE.md#query-optimization)

5. **Logging**: Implementar logging adecuado. Ver [ARCHITECTURE.md#debugging](ARCHITECTURE.md#debugging)

---

## 📞 Contacto y Soporte

- **Bugs/Issues**: Crear issue en GitHub
- **Documentación**: Actualizar el documento relevante
- **Cambios Arquitectura**: Actualizar ARCHITECTURE.md

---

**Versión de Documentación**: 1.0.0  
**Última actualización**: Marzo 2026  
**Creada el**: Marzo 2026

---

## 🎓 Recursos Externos Útiles

- **Django Docs**: https://docs.djangoproject.com/
- **PostgreSQL**: https://www.postgresql.org/docs/
- **Python**: https://docs.python.org/3/
- **Git**: https://git-scm.com/doc
- **OWASP Security**: https://owasp.org/
- **RESTful API**: https://restfulapi.net/

---

¿Necesitas ayuda? Consulta el documento relevante o crea un issue en el repositorio.
