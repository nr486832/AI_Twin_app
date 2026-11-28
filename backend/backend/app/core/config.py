    @property
    def app_name(self):
        return self.APP_NAME

    @property
    def app_version(self):
        return self.APP_VERSION

    @property
    def version(self):
        return self.APP_VERSION

    @property
    def ai_provider(self):
        return self.AI_PROVIDER

    @property
    def cors_origins(self):
        return self.CORS_ORIGINS

    @property
    def frontend_url(self):
        return self.CORS_ORIGINS[0] if self.CORS_ORIGINS else "http://localhost:5173"