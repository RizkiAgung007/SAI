DATA_DIREKTORAT = {
    "DIRUT": {
        "id_direk": 1,
        "name_direk": "Direktur Utama",
        "alias": "DU",
        "dept_alias": ["CS", "TMO", "IA", "LCP", "PGS"],
        "name": "axes",
        "email": "rizkiagung277@gmail.com"        
    },
    "DIRCO": {
        "id_direk": 2,
        "name_direk": "Direktur Commercial",
        "alias": "DC",
        "dept_alias": ["SAM", "BPC", "ATMSPM", "SDPM", "SIP", "RBU", "CPP", "DPP"],
        "name": "Sudarso",
        "email": "sudarso.du@jalin.co"        
    },
    "DIROP": {
        "id_direk": 3,
        "name_direk": "Direktur Operation",
        "alias": "DO",
        "dept_alias": ["BDO", "BOBO", "CMO"],
        "name": "Sudarso",
        "email": "sudarso.du@jalin.co"        
    },
    "EVCPS": {
        "id_direk": 4,
        "name_direk": "EVP Finance & Corporate Services",
        "alias": "EPC",
        "dept_alias": ["HCM", "CPFP", "FAT", "GA", "RFM", "HCGS", "SMO", "PROC"],
        "name": "Sudarso",
        "email": "sudarso.du@jalin.co"        
    },
    "DIRTO": {
        "id_direk": 5,
        "name_direk": "Direktur Technology",
        "alias": "DY",
        "dept_alias": ["ITGM", "VAS", "SDS", "ITIS", "ITSCM", "ETS", "DPS", "IAS", "CPS", "SIS", "ITIN", "SDM"],
        "name": "Agung",
        "email": "agun@gmail.com"        
    },
}

def get_director_access(user_email):
    """
    Mengecek apakah email cocok dengan email direktur pada config
    """
    if not user_email:
        return None
    
    # Normalkan email
    email_login = user_email.lower().strip()

    for code, data in DATA_DIREKTORAT.items():
        if email_login == data['email'].lower().strip():
            return data
        
    return None