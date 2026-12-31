from datetime import date, datetime, timezone

from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

from items.models import (
    BibliographicResource,
    Category,
    ConsultationDate,
    DirectSource,
    Image,
    KeyWord,
    Location,
    Material,
)
from main.agent_db import is_disposable
from people.models import (
    BibliographicResourceAuthor,
    Collective,
    Contact,
    ContactTag,
    DirectSourceAuthor,
)


class Command(BaseCommand):
    help = "Omple la base de dades amb dades de mostra per desenvolupament."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Esborra primer les dades d'items i people (no toca usuaris).",
        )

    def handle(self, *args, **options):
        if not is_disposable(connection):
            raise CommandError(
                "Aquesta ordre només funciona a la base de dades dels agents o de "
                "proves, perquè podria barrejar o esborrar dades reals."
            )
        with transaction.atomic():
            if options["reset"]:
                self._reset()
            created = self._populate()

        self.stdout.write(self.style.SUCCESS("Base de dades omplerta."))
        for label, count in created.items():
            self.stdout.write(f"  {label}: {count} nous")

    def _reset(self):
        DirectSource.objects.all().delete()
        BibliographicResource.objects.all().delete()
        ConsultationDate.objects.all().delete()
        Image.objects.all().delete()
        Location.objects.all().delete()
        Category.objects.all().delete()
        KeyWord.objects.all().delete()
        Material.objects.all().delete()
        Contact.objects.all().delete()
        ContactTag.objects.all().delete()
        DirectSourceAuthor.objects.all().delete()
        BibliographicResourceAuthor.objects.all().delete()
        Collective.objects.all().delete()
        self.stdout.write(
            self.style.WARNING("Dades existents d'items i people esborrades.")
        )

    def _populate(self):
        counts = {}

        locations = self._named(
            Location,
            [
                (
                    "Arxiu Nacional de Catalunya",
                    "Fons documentals a Sant Cugat del Vallès.",
                ),
                ("MACBA", "Museu d'Art Contemporani de Barcelona."),
                ("Biblioteca de Catalunya", "Col·leccions de cartells i publicacions."),
                ("Arxiu Fotogràfic de Barcelona", "Fons fotogràfic municipal."),
            ],
            counts,
        )

        categories = self._named(
            Category,
            [
                ("Cartellisme", "Cartells polítics i culturals."),
                ("Fotografia", "Registre fotogràfic de l'obra i el context."),
                ("Publicació", "Revistes, fullets i llibres."),
                ("Pintura mural", "Intervencions a l'espai urbà."),
            ],
            counts,
        )

        keywords = self._named(
            KeyWord,
            [
                ("Transició", None),
                ("Feminisme", None),
                ("Memòria històrica", None),
                ("Assemblea", None),
                ("Espai urbà", None),
            ],
            counts,
        )

        materials = self._named(
            Material,
            [
                ("Paper", "Cartell o fullet imprès."),
                ("Fotografia", "Còpia analògica o digital."),
                ("Tela", "Suport tèxtil."),
                ("Pintura", "Pintura sobre mur o taula."),
            ],
            counts,
        )

        collectives = {}
        for name, description, start, end in [
            (
                "Taller de Gràfica Popular",
                "Col·lectiu de disseny i impressió de cartells.",
                date(1976, 3, 1),
                date(1985, 12, 31),
            ),
            (
                "Assemblea de Dones",
                "Grup de treball sobre imatge i feminisme.",
                date(1978, 1, 15),
                None,
            ),
            (
                "Col·lectiu Fotogràfic Independent",
                "Fotògrafs documentals de l'espai urbà.",
                date(1980, 6, 1),
                date(1992, 9, 1),
            ),
        ]:
            obj, created = Collective.objects.get_or_create(
                name=name,
                defaults={
                    "description": description,
                    "start_date": start,
                    "end_date": end,
                },
            )
            collectives[name] = obj
            counts["Col·lectius"] = counts.get("Col·lectius", 0) + int(created)

        ds_authors = {}
        for name, surnames, birth, death, collective_names in [
            ("Marta", "Puig Serra", date(1952, 4, 12), None, ["Assemblea de Dones"]),
            (
                "Joan",
                "Roca Vidal",
                date(1948, 11, 3),
                date(2011, 2, 20),
                ["Taller de Gràfica Popular"],
            ),
            (
                "Núria",
                "Solé Camps",
                date(1955, 7, 22),
                None,
                ["Taller de Gràfica Popular", "Assemblea de Dones"],
            ),
            (
                "Pere",
                "Mas i Font",
                date(1950, 1, 8),
                None,
                ["Col·lectiu Fotogràfic Independent"],
            ),
        ]:
            obj, created = DirectSourceAuthor.objects.get_or_create(
                name=name,
                surnames=surnames,
                defaults={"birth_date": birth, "death_date": death},
            )
            if collective_names:
                obj.collectives.set([collectives[n] for n in collective_names])
            ds_authors[f"{name} {surnames}"] = obj
            counts["Autors fonts directes"] = counts.get(
                "Autors fonts directes", 0
            ) + int(created)

        br_authors = {}
        for name, surnames, birth, death in [
            ("Anna", "Ferrer Llobet", date(1964, 5, 19), None),
            ("Carles", "Vila i Costa", date(1959, 9, 2), None),
            ("Laura", "Giménez Bosch", date(1971, 12, 11), None),
        ]:
            obj, created = BibliographicResourceAuthor.objects.get_or_create(
                name=name,
                surnames=surnames,
                defaults={"birth_date": birth, "death_date": death},
            )
            br_authors[f"{name} {surnames}"] = obj
            counts["Autors recursos"] = counts.get("Autors recursos", 0) + int(created)

        tags = self._named(
            ContactTag,
            [
                ("Arxiu",),
                ("Investigació",),
                ("Museu",),
                ("Pendent visita",),
            ],
            counts,
            description_field=None,
        )

        contacts_spec = [
            (
                "Elena",
                "Martí Rovira",
                "934010101",
                "emarti@example.org",
                "Tècnica d'arxiu",
                False,
                "Contacte a l'ANC per al fons de cartells.",
                ["Arxiu"],
            ),
            (
                "Oriol",
                "Sánchez Pujol",
                "933220011",
                "osanchez@example.org",
                "Conservador",
                True,
                "Cal concertar visita al MACBA.",
                ["Museu", "Pendent visita"],
            ),
            (
                "Clara",
                "Bosch Riera",
                "938765432",
                "cbosch@example.org",
                "Investigadora",
                False,
                "Col·labora amb el buidatge bibliogràfic.",
                ["Investigació"],
            ),
        ]
        for (
            name,
            surnames,
            phone,
            email,
            position,
            pending,
            comments,
            tag_names,
        ) in contacts_spec:
            obj, created = Contact.objects.get_or_create(
                email=email,
                defaults={
                    "name": name,
                    "surnames": surnames,
                    "phone": phone,
                    "position": position,
                    "pending_arrange": pending,
                    "comments": comments,
                },
            )
            obj.tags.set([tags[t] for t in tag_names])
            counts["Contactes"] = counts.get("Contactes", 0) + int(created)

        images = {}
        for title, url in [
            ("Cartell 1 de maig", "https://picsum.photos/id/1015/800/600"),
            ("Detall del cartell 1 de maig", "https://picsum.photos/id/1016/800/600"),
            ("Mural del Raval", "https://picsum.photos/id/1025/800/600"),
            ("Vista general del mural", "https://picsum.photos/id/1024/800/600"),
            ("Fotografia d'assemblea", "https://picsum.photos/id/1011/800/600"),
            ("Retrat de grup", "https://picsum.photos/id/1012/800/600"),
        ]:
            obj, created = Image.objects.get_or_create(
                title=title, defaults={"url": url}
            )
            images[title] = obj
            counts["Imatges"] = counts.get("Imatges", 0) + int(created)

        consultations = {}
        for key, when, notes in [
            (
                "anc-2023",
                datetime(2023, 5, 12, 10, 30, tzinfo=timezone.utc),
                "Consulta del fons de cartells a l'ANC.",
            ),
            (
                "macba-2023",
                datetime(2023, 9, 4, 16, 0, tzinfo=timezone.utc),
                "Revisió de reproduccions fotogràfiques.",
            ),
            (
                "bc-2024",
                datetime(2024, 2, 18, 11, 15, tzinfo=timezone.utc),
                "Cerca de publicacions periòdiques.",
            ),
        ]:
            obj, created = ConsultationDate.objects.get_or_create(
                date=when, defaults={"notes": notes}
            )
            consultations[key] = obj
            counts["Dates de consulta"] = counts.get("Dates de consulta", 0) + int(
                created
            )

        sources = {}
        source_specs = [
            {
                "title": "Cartell del Primer de Maig",
                "date": date(1978, 5, 1),
                "location": locations["Arxiu Nacional de Catalunya"],
                "collective": collectives["Taller de Gràfica Popular"],
                "works_nature": "o",
                "origin": "Donació particular",
                "thematic": "Moviment obrer",
                "critical_component": True,
                "message_lecture": "Crida a la vaga i a la unitat sindical.",
                "main_photo": images["Cartell 1 de maig"],
                "aux": [images["Detall del cartell 1 de maig"]],
                "categories": [categories["Cartellisme"]],
                "authors": [
                    ds_authors["Joan Roca Vidal"],
                    ds_authors["Núria Solé Camps"],
                ],
                "materials": [materials["Paper"]],
                "consultations": [consultations["anc-2023"]],
            },
            {
                "title": "Mural del Raval",
                "date": date(1981, 6, 15),
                "location": locations["MACBA"],
                "collective": collectives["Assemblea de Dones"],
                "works_nature": "rf",
                "origin": "Documentació de camp",
                "thematic": "Drets de les dones",
                "critical_component": True,
                "message_lecture": "Reivindicació de l'espai públic com a lloc de memòria.",
                "main_photo": images["Mural del Raval"],
                "aux": [images["Vista general del mural"]],
                "categories": [categories["Pintura mural"], categories["Fotografia"]],
                "authors": [ds_authors["Marta Puig Serra"]],
                "materials": [materials["Pintura"], materials["Fotografia"]],
                "consultations": [consultations["macba-2023"]],
            },
            {
                "title": "Assemblea al barri Gòtic",
                "date": date(1980, 11, 8),
                "location": locations["Arxiu Fotogràfic de Barcelona"],
                "collective": collectives["Col·lectiu Fotogràfic Independent"],
                "works_nature": "cp",
                "origin": "Còpia de treball de l'arxiu",
                "thematic": "Vida associativa",
                "critical_component": False,
                "message_lecture": "Registre documental d'una assemblea veïnal.",
                "main_photo": images["Fotografia d'assemblea"],
                "aux": [images["Retrat de grup"]],
                "categories": [categories["Fotografia"]],
                "authors": [ds_authors["Pere Mas i Font"]],
                "materials": [materials["Fotografia"]],
                "consultations": [consultations["bc-2024"]],
            },
        ]
        for spec in source_specs:
            obj, created = DirectSource.objects.get_or_create(
                title=spec["title"],
                defaults={
                    "date": spec["date"],
                    "location": spec["location"],
                    "collective": spec["collective"],
                    "works_nature": spec["works_nature"],
                    "origin": spec["origin"],
                    "thematic": spec["thematic"],
                    "critical_component": spec["critical_component"],
                    "message_lecture": spec["message_lecture"],
                    "main_photo": spec["main_photo"],
                },
            )
            obj.aux_photos.set(spec["aux"])
            obj.categories.set(spec["categories"])
            obj.authors.set(spec["authors"])
            obj.materials.set(spec["materials"])
            obj.consultation_dates.set(spec["consultations"])
            sources[spec["title"]] = obj
            counts["Fonts directes"] = counts.get("Fonts directes", 0) + int(created)

        resources = [
            {
                "title": "Imatge i política a la Transició catalana",
                "date": date(2015, 3, 1),
                "authors": [br_authors["Anna Ferrer Llobet"]],
                "categories": [categories["Cartellisme"], categories["Publicació"]],
                "key_words": [keywords["Transició"], keywords["Assemblea"]],
                "direct_sources": [sources["Cartell del Primer de Maig"]],
            },
            {
                "title": "Murals i memòria als barris de Barcelona",
                "date": date(2018, 10, 12),
                "authors": [
                    br_authors["Carles Vila i Costa"],
                    br_authors["Laura Giménez Bosch"],
                ],
                "categories": [categories["Pintura mural"]],
                "key_words": [keywords["Memòria històrica"], keywords["Espai urbà"]],
                "direct_sources": [sources["Mural del Raval"]],
            },
            {
                "title": "Fotografia documental i moviment veïnal",
                "date": date(2021, 6, 20),
                "authors": [br_authors["Laura Giménez Bosch"]],
                "categories": [categories["Fotografia"], categories["Publicació"]],
                "key_words": [keywords["Assemblea"], keywords["Feminisme"]],
                "direct_sources": [
                    sources["Assemblea al barri Gòtic"],
                    sources["Mural del Raval"],
                ],
            },
        ]
        for spec in resources:
            obj, created = BibliographicResource.objects.get_or_create(
                title=spec["title"],
                defaults={"date": spec["date"]},
            )
            obj.authors.set(spec["authors"])
            obj.categories.set(spec["categories"])
            obj.key_words.set(spec["key_words"])
            obj.direct_sources.set(spec["direct_sources"])
            counts["Recursos bibliogràfics"] = counts.get(
                "Recursos bibliogràfics", 0
            ) + int(created)

        return counts

    def _named(self, model, rows, counts, description_field="description"):
        objects = {}
        label = str(model._meta.verbose_name_plural)
        for row in rows:
            name = row[0]
            defaults = {}
            if description_field and len(row) > 1:
                defaults[description_field] = row[1]
            obj, created = model.objects.get_or_create(name=name, defaults=defaults)
            objects[name] = obj
            counts[label] = counts.get(label, 0) + int(created)
        return objects
