from rest_framework.routers import SimpleRouter

from apps.accounts.apis import AccountViewSet, AuthViewSet

app_name = 'accounts'

router = SimpleRouter()
router.register('accounts', AccountViewSet, basename='accounts')
router.register('auth', AuthViewSet, basename='auth')

urlpatterns = router.urls
