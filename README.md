# WinFlow
A job work flow management tool
python manage.py makemigrations
python manage.py migrate --database=main


# Helper to deal with any Update to server
python manage.py db_operator --interval 15

# Redis command
redis-server redis.conf
redis-cli ping
redis-cli shutdown
127.0.0.1:8888


 """
    {
        # uuid1's children is uuid3
        "edges": {
            "uuid1": ["uuid3"],
            "uuid2": ["uuid4", "uuid7"],
            "uuid4": ["uuid5", "uuid7"]
        }
        # uuid3's parent is uuid1
        "rev_edges": { 
            "uuid3": ["uuid1"],
            "uuid4": ["uuid2"],
            "uuid5": ["uuid4"]
            "uuid7": ["uuid4","uuid2"]
        }
    }
    """