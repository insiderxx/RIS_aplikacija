from rest_framework import generics
from rest_framework.permissions import IsAuthenticated, AllowAny, BasePermission
from rest_framework.exceptions import ValidationError
from rest_framework.views import APIView
from rest_framework.response import Response

from django.utils.dateparse import parse_date
from django.shortcuts import get_object_or_404


from datetime import date

from rezervacije.models import Igrisca, Oprema, Rezervacija, User
from .serializers import IgriscaSerializer, OpremaSerializer, RegistracijaSerializer, RezervacijaSerializer, TrenerSerializer, UporabnikSerializer, AdminSpremeniVlogoSerializer, TrenerCenaSerializer

#vrne JSON vseh aktivnih igrišč
class IgriscaListAPIView(generics.ListAPIView):
    serializer_class = IgriscaSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Igrisca.objects.filter(aktivno=True)


#vrne json vseh aktivni opreme
class OpremaListAPI(generics.ListAPIView):
    serializer_class = OpremaSerializer
    permission_classes = [IsAuthenticated] #samo prijavljen

    def get_queryset(self):
        return Oprema.objects.filter(aktivno=True)

#registrira uporabnika
class RegistracijaAPIView(generics.CreateAPIView):
    serializer_class = RegistracijaSerializer
    permission_classes = [AllowAny] #kdorkoli

#rezervacije
class RezervacijaAPIView(generics.ListCreateAPIView):
    serializer_class = RezervacijaSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        #ustvari in samodejno poveže z trenutnim uporabnikom
        trener = serializer.validated_data.get("trener")

        if trener:
            status = Rezervacija.Status.CAKAJOCA
        else:
            status = Rezervacija.Status.POTRJENA

        serializer.save(
            uporabnik=self.request.user,
            status=status
        )


    def get_queryset(self):
        datum = self.request.query_params.get("datum")
        if not datum:
            raise ValidationError("Datum je obvezen.")
        datum = parse_date(datum)

        if datum is None:
            raise ValidationError("Datum ni v pravilni obliki.")

        return Rezervacija.objects.filter(
            datum = datum,
            status__in = [
                Rezervacija.Status.CAKAJOCA,
                Rezervacija.Status.POTRJENA
            ],
            
        ).select_related(
            "igrisca",
            "uporabnik"
        ).order_by(
            "igrisca_id",
            "ura_zacetek"
        )

#za trenerje
class SamoTrener(BasePermission):

#dovolimo samo prijavljenim trenerjem
    def has_permission(self, request, view):
        return (
            request.user.is_authenticated and request.user.je_trener()
        )

class TrenerZahteveAPIView(APIView):
    permission_classes = [SamoTrener]

    def get(self, request):
        cakajoce = Rezervacija.objects.filter(
            trener=request.user,
            status=Rezervacija.Status.CAKAJOCA
        ).select_related(
            "uporabnik","igrisca"
        ).order_by(
            "datum","ura_zacetek"
        )

        potrjene = Rezervacija.objects.filter(
            trener=request.user,
            status=Rezervacija.Status.POTRJENA,
            datum__gte=date.today()
        ).select_related(
            "uporabnik","igrisca"
        ).order_by(
            "datum","ura_zacetek"
        )

        return Response({
            "cakajoce": RezervacijaSerializer(cakajoce, many=True).data,
            "potrjene": RezervacijaSerializer(potrjene, many=True).data
        })

#potrditev treninga
class PotrdiTreningAPIView(APIView):
    permission_classes = [SamoTrener]

    def post(self, request, rezervacija_id):
        rez = get_object_or_404(
            Rezervacija,
            id = rezervacija_id,
            trener = request.user,
            status = Rezervacija.Status.CAKAJOCA
        )
        # preveri če ima trener že potrjen prekrivajoči trening
        konflikt = Rezervacija.objects.filter(
            trener = request.user,
            datum = rez.datum,
            status = Rezervacija.Status.POTRJENA,
            ura_zacetek__lt = rez.ura_konec,
            ura_konec__gt = rez.ura_zacetek
        ).exclude(
            id = rez.id
        ).exists()

        if konflikt:
            raise ValidationError("V tem terminu že imaš potrjen trening")

        #drugače potrdi in shrani
        rez.status = Rezervacija.Status.POTRJENA
        rez.save()


        return Response({
            "sporocilo": "Trening je bil uspešno potrjen.",
            "rezervacija": RezervacijaSerializer(rez).data
        })

#zavračanje treninga
class ZavrniTreningAPIView(APIView):
    permission_classes = [SamoTrener]

    def post(self, request, rezervacija_id):

        rez = get_object_or_404(
                Rezervacija,
                id = rezervacija_id,
                trener = request.user,
                status = Rezervacija.Status.CAKAJOCA
            )
        rez.status = Rezervacija.Status.ZAVRNJENA
        rez.save()

        return Response({
            "sporocilo": "Trening je bil zavrnjen.",
            "rezervacija": RezervacijaSerializer(rez).data
        })


#seznam trenerjev 
class TrenerjiListAPIView(generics.ListAPIView):
    serializer_class = TrenerSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return User.objects.filter(
            role=User.Role.TRENER,
            is_active=True
        )
#vsak dobi le svoje rezervacije
class MojeRezervacijeAPIView(generics.ListAPIView):
    serializer_class = RezervacijaSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Rezervacija.objects.filter(
            uporabnik=self.request.user
        ).select_related(
            "igrisca", "trener"
        ).prefetch_related(
            "oprema"
        ).order_by(
            "-datum", "-ura_zacetek"
        )


#preklic rezervacije

class PreklicRezervacijeAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, rezervacija_id):
        rezervacija = get_object_or_404(
            Rezervacija,
            id=rezervacija_id,
            uporabnik=request.user
        )

        if rezervacija.status in  [
            Rezervacija.Status.PREKLICANA,
            Rezervacija.Status.ZAVRNJENA
        ]:
            raise ValidationError("Te rezervacije ni mogoče preklicati.")

        rezervacija.status = Rezervacija.Status.PREKLICANA
        rezervacija.save()

        return Response({
            "sporocilo": "Rezervacija je bila uspešno preklicana."
        })

#podatki o uporabniku
class UporabnikAPIView(generics.RetrieveAPIView):
    serializer_class = UporabnikSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


#samo za administratorja
class SamoAdministrator(BasePermission):
    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and request.user.je_admin()
        )

#admin ustvari igrisce
class AdminIgriscaListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = IgriscaSerializer
    permission_classes = [SamoAdministrator]

#mora vse dobit tudi neaktivirana
    def get_queryset(self):
        return Igrisca.objects.all()

#da bo loh urejal PATCH
class AdminIgriscaDetailAPIView(generics.RetrieveUpdateAPIView):
    serializer_class = IgriscaSerializer
    permission_classes = [SamoAdministrator]
    queryset = Igrisca.objects.all()


#admin ustvari in pregleda vso opremo
class AdminOpremaListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = OpremaSerializer
    permission_classes = [SamoAdministrator]

    def get_queryset(self):
        return Oprema.objects.all()

#admin ureja opremo s patch
class AdminOpremaDetailAPIView(generics.RetrieveUpdateAPIView):
    serializer_class = OpremaSerializer
    permission_classes = [SamoAdministrator]
    queryset = Oprema.objects.all()

#admin vidi vse uporabnike
class AdminUporabnikiListAPIView(generics.ListAPIView):
    serializer_class = UporabnikSerializer
    permission_classes = [SamoAdministrator]

    def get_queryset(self):
        return User.objects.all().order_by("username")

#spreminjanje vloge uporabnikov in trenerjev, ne adminov
class AdminSpremeniVlogoAPIView(generics.UpdateAPIView):
    serializer_class = AdminSpremeniVlogoSerializer
    permission_classes = [SamoAdministrator]
    queryset = User.objects.all()
    http_method_names = ["patch", "head", "options"] #samo to dovolimo

    def get_object(self):
        uporabnik = super().get_object()

        if uporabnik.je_admin():
            raise ValidationError(
                "Vloge administratorja ni mogoče spreminjati."
            )

        return uporabnik

#da bo trener lahko spreminjal svojo ceno
class TrenerCenaAPIView(generics.RetrieveUpdateAPIView):
    serializer_class = TrenerCenaSerializer
    permission_classes = [SamoTrener]

    def get_object(self):
        return self.request.user #vrne trenutnega prijavljenega