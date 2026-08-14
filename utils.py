from dotenv import load_dotenv

load_dotenv()


def get_user_info(session):
    user_info = {}
    if 'user' in session:
        session_info = session['user']
        user_info['org'] = session_info.get('org')
        user_info['name'] = session_info.get('name')
        user_info['email'] = session_info.get('email')
        user_info['role'] = session_info.get('role')
        if user_info.get('email'):
            user_info['domain'] = user_info['email'].split('@')[-1]
    return user_info


SAI_ROLES = {
    'Audit Monitoring', 'Auditee', 'Direktur', 'Anggota',
    'Ketua Tim', 'VP Audit Internal', 'Admin Audit', 'admin',
}


def has_sai_role(user_role):
    if not user_role:
        return False
    roles = user_role if isinstance(user_role, list) else [user_role]
    return any(r in SAI_ROLES for r in roles)
