from rest_framework import serializers
from rezervacije.models import Igrisca, Oprema, Rezervacija

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password


User = get_user_model()


class RegistracijaSerializer(serializers.ModelSerializer):
    #2 gesla za potrditev
    password = serializers.CharField(write_only=True) #nič ne vrne (POST)
    password2 = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ["username", "email", "telefon", "password", "password2"]

    def validate(self, podatki):
        if podatki["password"] != podatki["password2"]:
            raise serializers.ValidationError(
                {"password2": "Gesli se ne ujemata"}
            )
        validate_password(podatki["password"])
        return podatki

    #ustvari novega uporabnika, password se hashira
    def create(self, validated_data):
        validated_data.pop("password2")
        password = validated_data.pop("password")

        uporabnik = User.objects.create_user(
            password=password,
            **validated_data
        )
        return uporabnik

#za pretvorbo v JSON
class IgriscaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Igrisca
        fields = ["id", "ime", "povrsina", "aktivno", "cena_ura" ]


class OpremaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Oprema
        fields = ["id", "ime", "kolicina", "cena_ura", "aktivno" ]


class RezervacijaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Rezervacija
        fields = ["id", "igrisca", "datum", "ura_zacetek", "ura_konec", "trener", "oprema", "status", "ustvarjena"]
        read_only_fields = ["id", "status", "ustvarjena"]#ostale lahko uporabnik spreminja

    def validate(self, podatki):
        igrisce = podatki["igrisca"]
        datum = podatki["datum"]
        ura_zacetek = podatki["ura_zacetek"]
        ura_konec = podatki["ura_konec"]

        #preverimo da je začetna ura pred kočno uro
        if (ura_zacetek >= ura_konec):
            raise serializers.ValidationError(
                "Končna ura mora biti poznejša od začetne ure"
            )
        #poiscemo rezrevacije istega igrišča na isti datum, ki se časovno prekrivajo - to želimo prprečit
        obstojeca_rezervacija = Rezervacija.objects.filter(
            igrisca = igrisce,
            datum = datum,
            ura_zacetek__lt=ura_konec,#da se zacne pred nasim koncom
            ura_konec__gt = ura_zacetek,#da se konca po nasem zacetku - ce se prekriva
            status__in = [
                Rezervacija.Status.CAKAJOCA,
                Rezervacija.Status.POTRJENA
            ]#ce obstaja
        ).exists()

        if obstojeca_rezervacija:
            raise serializers.ValidationError("Izbrani termin je že zaseden. Izberi drugi termin")
        return podatki


class TrenerSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            "id", "username", "telefon", "cena_ura"
              ]

#dobimo podatke o uporabniku - predvsem vlogo in se nekaj podatkov za osebni prikaz
class UporabnikSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            "id", 
            "username",
            "email",
            "telefon",
            "role"
        ]

#spreminjanje vloge v trenerja in izven - ne posega v admine ali druge atribute kot je role
class AdminSpremeniVlogoSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["role"]

    def validate_role(self,value):
        if value not in [User.Role.UPORABNIK, User.Role.TRENER]:
            raise serializers.ValidationError(
                "Dovoljeno je spreminjanje samo vlog uporabnik in trener"
            )
        return value

#za trenerja da lahko svojo ceno spremeni
class TrenerCenaSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["cena_ura"]

    #da bo pravilna cena
    def validate_cena_ura(self, value):
        if value <= 0:
            raise serializers.ValidationError(
                "Urna postavka mora biti večja od 0"
            )
        return value