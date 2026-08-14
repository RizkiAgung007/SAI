from application import create_app

app = create_app()

if __name__ == '__main__':
    import os
    print('[SAI] Database ->', os.getenv('SAI_LOCAL_DATABASE', 'sai_local'))
    print('[SAI] Google OAuth redirect ->', os.getenv('redirect_uri_google_dev'))
    app.run(host='0.0.0.0', port=8000, debug=True)
