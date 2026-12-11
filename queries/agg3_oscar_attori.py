from pymongo import MongoClient

CATEGORIE_ATTORI = [
    "ACTOR IN A LEADING ROLE",
    "ACTOR IN A SUPPORTING ROLE",
    "ACTRESS IN A LEADING ROLE",
    "ACTRESS IN A SUPPORTING ROLE",
]


def main():
    client = MongoClient("mongodb://localhost:27017/")
    db = client["progetto_dms"]
    try:
        pipeline = [
            {
                "$match": {
                    "Category": {"$in": CATEGORIE_ATTORI},
                    "Name": {"$type": "string", "$nin": ["", "NaN", "nan", "None"]},
                }
            },
            {
                "$group": {
                    "_id": "$Name",
                    "numero_riconoscimenti": {"$sum": 1},
                    "film": {"$addToSet": "$Film"},
                    "categorie": {"$addToSet": "$Category"},
                    "anni": {"$addToSet": "$Year"},
                }
            },
            {"$sort": {"numero_riconoscimenti": -1, "_id": 1}},
            {"$limit": 20},
            {
                "$project": {
                    "_id": 0,
                    "nome": "$_id",
                    "numero_riconoscimenti": 1,
                    "film": 1,
                    "categorie": 1,
                    "anni": 1,
                }
            },
        ]
        for doc in db.oscar.aggregate(pipeline, allowDiskUse=True):
            print(doc)
    finally:
        client.close()


if __name__ == "__main__":
    main()