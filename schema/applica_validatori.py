from pymongo import MongoClient
from pymongo.errors import PyMongoError

client = MongoClient("mongodb://localhost:27017/")
db = client["progetto_dms"]

schemi = {
    "film": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["_id", "titolo"],
            "properties": {
                "_id": {"bsonType": "string", "pattern": "^tt\\d+$"},
                "titolo": {"bsonType": "string"},
                "anno": {"bsonType": ["int", "long", "null"]},
                "durata": {"bsonType": ["int", "long", "null"]},
                "generi": {"bsonType": ["array", "null"]},
                "valutazioni": {
                    "oneOf": [
                        {
                            "bsonType": "object",
                            "properties": {
                                "voto_medio": {
                                    "bsonType": ["double", "int"],
                                    "minimum": 0,
                                    "maximum": 10,
                                },
                                "numero_voti": {
                                    "bsonType": ["int", "long"],
                                    "minimum": 0,
                                },
                            },
                        },
                        {"bsonType": "null"},
                    ]
                },
                "cast_e_crew": {
                    "oneOf": [
                        {
                            "bsonType": "array",
                            "items": {
                                "bsonType": "object",
                                "required": ["id_persona", "ruolo"],
                                "properties": {
                                    "id_persona": {
                                        "bsonType": "string",
                                        "pattern": "^nm\\d+$",
                                    },
                                    "ruolo": {"bsonType": "string"},
                                    "personaggio": {
                                        "oneOf": [
                                            {
                                                "bsonType": "array",
                                                "items": {"bsonType": "string"},
                                            },
                                            {"bsonType": "null"},
                                        ]
                                    },
                                },
                            },
                        },
                        {"bsonType": "null"},
                    ]
                }
            }
        }
    },
    "persone": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["_id", "nome"],
            "properties": {
                "_id": {"bsonType": "string", "pattern": "^nm\\d+$"},
                "nome": {"bsonType": "string"},
                "anno_nascita": {"bsonType": ["int", "long", "null"]},
                "anno_morte": {"bsonType": ["int", "long", "null"]},
                "professioni": {"bsonType": ["array", "null"]},
                "film_celebri_refs": {"bsonType": ["array", "null"]}
            }
        }
    },
    "finanze": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["imdb_id"],
            "properties": {
                "_id": {"bsonType": "objectId"},
                "imdb_id": {"bsonType": "string"},
                "budget": {"bsonType": ["int", "long", "double", "null"], "minimum": 0},
                "revenue": {"bsonType": ["int", "long", "double", "null"], "minimum": 0}
            }
        }
    },
    "oscar": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["FilmId"],
            "properties": {
                "_id": {"bsonType": "objectId"},
                "Year": {"bsonType": ["string", "null"]},
                "Category": {"bsonType": ["string", "null"]},
                "Name": {"bsonType": ["string", "null"]},
                "Film": {"bsonType": ["string", "null"]},
                "FilmId": {"bsonType": "string"}
            }
        }
    }
}

for coll_name, validator in schemi.items():
    db.command({
        "collMod": coll_name,
        "validator": validator,
        "validationLevel": "moderate"
    })
    print(f"Validatore applicato a '{coll_name}'.")

print("\n--- TEST INSERIMENTO RIFIUTATO ---")
try:
    db.film.insert_one({
        "_id": "tt9999999",
        "titolo": "Test Non Valido",
        "anno": "duemilaventisei"
    })
except PyMongoError as e:
    print("Errore catturato:")
    print(e)