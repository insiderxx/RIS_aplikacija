from django.urls import path
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

from rest_framework_simplejwt.views import TokenBlacklistView

from .views import (IgriscaListAPIView, 
                    OpremaListAPI, 
                    RegistracijaAPIView, 
                    RezervacijaAPIView, 
                    TrenerZahteveAPIView, 
                    PotrdiTreningAPIView, 
                    ZavrniTreningAPIView, 
                    TrenerjiListAPIView,
                    MojeRezervacijeAPIView,
                    PreklicRezervacijeAPIView,
                    UporabnikAPIView,
                    AdminIgriscaDetailAPIView,
                    AdminIgriscaListCreateAPIView,
                    AdminOpremaDetailAPIView,
                    AdminOpremaListCreateAPIView,
                    AdminUporabnikiListAPIView,
                    AdminSpremeniVlogoAPIView,
                    TrenerCenaAPIView
                    )


urlpatterns = [

    #registracija
    path("registracija/", RegistracijaAPIView.as_view(), name="api_registracija"),

    #prijava in JSON Web Token (django uporablja za dostop, refresh po preteku prejšnjega)
    path("token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),

    #podatki
    path("igrisca/", IgriscaListAPIView.as_view(), name="api_igrisca"),
    path("oprema/", OpremaListAPI.as_view(), name="api_oprema"),
    path("rezervacije/", RezervacijaAPIView.as_view(), name="api_rezervacije"),

    #trener
    path("trener/zahteve/", TrenerZahteveAPIView.as_view(), name="trener_zahteve"),
    path("trener/rezervacije/<int:rezervacija_id>/potrdi/", PotrdiTreningAPIView.as_view(), name="potrdi_trening"),
    path("trener/rezervacije/<int:rezervacija_id>/zavrni/", ZavrniTreningAPIView.as_view(), name="zavrni_trening"),

    path("trenerji/", TrenerjiListAPIView.as_view(), name="seznam_trenerjev"),

    #rezervacije uporabnika
    path("moje-rezervacije/", MojeRezervacijeAPIView.as_view(), name="moje_rezervacije_api"),

    #preklic rezervacije
    path("rezervacije/<int:rezervacija_id>/preklic/", PreklicRezervacijeAPIView.as_view(), name="preklic_rezervacije"),

    #podatki o uporabniku
    path("uporabnik/", UporabnikAPIView.as_view(), name="api_uporabnik"),

    #odjava - razveljavi refresh token, ne more novega dobiti, access pa se vendo deluje za svoj čas
    path("odjava/", TokenBlacklistView.as_view(), name="api_odjava"),

    #administrator stvari
    #igrrisca
    path("admin/igrisca/", AdminIgriscaListCreateAPIView.as_view(), name="api_admin_igrisca"),
    path("admin/igrisca/<int:pk>/", AdminIgriscaDetailAPIView.as_view(), name="api_admin_igrisca_detail"),
    #oprema
    path("admin/oprema/", AdminOpremaListCreateAPIView.as_view(), name="api_admin_oprema"),
    path("admin/oprema/<int:pk>/", AdminOpremaDetailAPIView.as_view(), name="api_admin_oprema_detail"),
    #uporabniki
    path("admin/uporabniki/", AdminUporabnikiListAPIView.as_view(), name="api_admin_uporabniki"),
    path("admin/uporabniki/<int:pk>/vloga/", AdminSpremeniVlogoAPIView.as_view(), name="api_admin_spremeni_vlogo"),


    #trener cena
    path("trener/cena/", TrenerCenaAPIView.as_view(), name="api_trener_cena"),
]