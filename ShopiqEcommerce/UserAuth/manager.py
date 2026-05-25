from django.contrib.auth.base_user import BaseUserManager

class UserManager(BaseUserManager):
    def create_user(self, email, password=None,created_by=None, **extra_fields):
        # Validate input fields (email, password, etc.)
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.created_by = created_by
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        # Similar to create_user, but with admin privileges
        user = self.create_user(email, password, **extra_fields)
        user.is_admin = True
        user.is_staff = True
        user.is_superuser = True
        user.save(using=self._db)
        return user