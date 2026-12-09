from rest_framework.permissions import BasePermission


class HasRole(BasePermission):
    allowed_roles: tuple[str, ...] = ()

    @classmethod
    def with_roles(cls, *role_codes: str):
        return type(
            f"HasRole_{'_'.join(role_codes)}",
            (cls,),
            {"allowed_roles": role_codes},
        )

    def has_permission(self, request, view) -> bool:
        user = request.user
        if not user or not user.is_authenticated:
            return False
        return user.has_role(*self.allowed_roles)