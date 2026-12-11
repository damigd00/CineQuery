from pymongo import MongoClient

client = MongoClient("mongodb://localhost:27017/")
db = client["progetto_dms"]

# DELETE (OP6): Rimozione del record Oscar di test
res_delete = db.oscar.delete_one(
    {"Year": "TEST", "Category": "TEST CRUD", "FilmId": "tt1375666"}
)
print("DELETE (rimozione Oscar di test) - deleted_count:", res_delete.deleted_count)