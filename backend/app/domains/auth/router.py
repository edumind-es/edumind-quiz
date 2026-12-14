from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session
from sqlalchemy import or_
from fastapi.security import OAuth2PasswordRequestForm
from app.core.database import get_db
from app.core.security import verify_password, get_password_hash, create_access_token
from app.core.config import MINUTOS_SESION_DOCENTE, registro_abierto
from app.core.limite import comprobar_bloqueo, anotar_fallo
from .models import User, UserRole
from app.core import instalacion
from .schemas import Instalacion, UserCreate

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/register/status", response_model=dict)
def register_status():
    """Indica al frontend si este servidor admite altas de docentes."""
    return {"open": registro_abierto()}


@router.post("/register", response_model=dict)
def register(user: UserCreate, db: Session = Depends(get_db)):
    if not registro_abierto():
        raise HTTPException(
            status_code=403,
            detail="El registro de docentes está cerrado en este servidor. Pide el alta a quien lo administra.",
        )
    # Comprobar nombre de usuario
    if db.query(User).filter(User.username == user.username).first():
        raise HTTPException(status_code=400, detail="Ese nombre de usuario ya existe")

    # Comprobar el correo solo si se ha indicado
    if user.email and db.query(User).filter(User.email == user.email).first():
        raise HTTPException(status_code=400, detail="Ese correo ya está registrado")

    hashed_password = get_password_hash(user.password)
    new_user = User(username=user.username, email=user.email, hashed_password=hashed_password, role=UserRole.TEACHER.value)
    db.add(new_user)
    db.commit()
    return {"message": "Usuario creado"}


@router.post("/token")
def login_for_access_token(request: Request, form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    comprobar_bloqueo(request, "docente")
    # Se acepta nombre de usuario o correo
    user = db.query(User).filter(
        or_(User.username == form_data.username, User.email == form_data.username)
    ).first()

    if not user or not verify_password(form_data.password, user.hashed_password):
        anotar_fallo(request, "docente")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario o contraseña incorrectos",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(
        {"sub": user.username, "role": user.role, "user_id": user.id}, MINUTOS_SESION_DOCENTE
    )
    return {"access_token": access_token, "token_type": "bearer", "role": user.role, "username": user.username}


@router.post("/setup", response_model=dict, status_code=201)
def primera_instalacion(datos: Instalacion, request: Request, db: Session = Depends(get_db)):
    """Crea la primera cuenta de docente. Solo funciona mientras no exista ninguna
    y exige el código que el servidor escribió en su registro al arrancar."""
    if instalacion.hay_docentes(db):
        raise HTTPException(status_code=409, detail="Esta instalación ya tiene cuentas. Entra con la tuya.")
    comprobar_bloqueo(request, "instalacion")
    if not instalacion.codigo_valido(datos.code):
        anotar_fallo(request, "instalacion")
        raise HTTPException(status_code=403, detail="El código de instalación no es correcto. Está en el registro del servidor.")
    db.add(User(username=datos.username, email=datos.email, hashed_password=get_password_hash(datos.password), role=UserRole.TEACHER.value))
    db.commit()
    instalacion.terminar()
    return {"message": "Cuenta creada"}
