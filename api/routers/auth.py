from fastapi import APIRouter, Depends, HTTPException, status
from api.models.schemas import (
    LoginRequest, SignUpRequest, AuthResponse,
)
from api.services.auth_service import (
    hash_password, verify_password, create_access_token, get_current_user,
)
from api.services.supabase_client import get_supabase, get_admin_supabase

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=AuthResponse)
async def login(request: LoginRequest):
    supabase = get_supabase()

    try:
        auth_response = supabase.auth.sign_in_with_password({
            "email": request.email,
            "password": request.password,
        })

        user = auth_response.user
        if not user:
            raise HTTPException(status_code=401, detail="Invalid credentials")

        token = create_access_token(user.id)

        profile = supabase.table("profiles").select("name").eq("id", user.id).single().execute()
        name = profile.data.get("name", user.email) if profile.data else user.email

        return AuthResponse(
            access_token=token,
            refresh_token=auth_response.session.refresh_token if auth_response.session else "",
            user_id=user.id,
            name=name,
        )
    except Exception as e:
        raise HTTPException(status_code=401, detail="Invalid email or password")


@router.post("/signup", response_model=AuthResponse)
async def signup(request: SignUpRequest):
    admin_supabase = get_admin_supabase()

    try:
        auth_response = admin_supabase.auth.admin.create_user({
            "email": request.email,
            "password": request.password,
            "email_confirm": True,
        })

        user = auth_response.user
        if not user:
            raise HTTPException(status_code=400, detail="Could not create user")

        admin_supabase.table("profiles").insert({
            "id": user.id,
            "name": request.name,
            "email": request.email,
        }).execute()

        token = create_access_token(user.id)

        return AuthResponse(
            access_token=token,
            refresh_token="",
            user_id=user.id,
            name=request.name,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/me")
async def me(user: dict = Depends(get_current_user)):
    return {
        "id": user["id"],
        "name": user.get("name", ""),
        "email": user.get("email", ""),
    }
