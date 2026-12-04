# Generic messages used by the exception handler for every module.
VALIDATION_ERROR_MESSAGE = 'Error de validación'
INTERNAL_SERVER_ERROR_MESSAGE = 'Error interno del servidor'
NOT_FOUND_MESSAGE = 'Recurso no encontrado'
RATE_LIMITED_MESSAGE = 'Hiciste muchas consultas. Espera un momento.'
# One single text for any credential failure (conventions/contracts.md §5).
UNAUTHENTICATED_MESSAGE = 'Inicia sesión para continuar.'

# Generic error codes (conventions/contracts.md §3).
AUTHENTICATION_FAILED_CODE = 'authentication_failed'
NOT_AUTHENTICATED_CODE = 'not_authenticated'
VALIDATION_ERROR_CODE = 'validation_error'
NOT_FOUND_CODE = 'not_found'
RATE_LIMITED_CODE = 'rate_limited'
INTERNAL_ERROR_CODE = 'internal_error'

# Validation codes of shape (a field missing, empty or of the wrong type): 400. Every
# other code is of content: 422.
SHAPE_ERROR_CODES = frozenset(
    {
        'required',
        'null',
        'blank',
        'invalid',
        'invalid_choice',
        'not_a_list',
        'not_a_dict',
        'empty',
        'null_characters_not_allowed',
        'surrogate_characters_not_allowed',
    }
)

# What a 401 answers: the token travels as "Authorization: Bearer".
WWW_AUTHENTICATE_BEARER = 'Bearer realm="api"'

# Operation switches: a name an operation is looked up by, editable in the admin.
SWITCH_NAME_PATTERN = r'^[a-z][a-z0-9_]{2,49}$'
SWITCH_NAME_MAX_LENGTH = 50
SWITCH_DESCRIPTION_MAX_LENGTH = 200
SWITCH_NAME_INVALID = (
    'Usa de 3 a 50 caracteres: letras minúsculas, números y _, empezando con una letra.'
)
SWITCH_NAME_LABEL = 'nombre'
SWITCH_ENABLED_LABEL = 'encendido'
SWITCH_DESCRIPTION_LABEL = 'qué controla'
SWITCH_UPDATED_AT_LABEL = 'último cambio'
SWITCH_VERBOSE_NAME = 'interruptor de operación'
SWITCH_VERBOSE_NAME_PLURAL = 'interruptores de operación'

# Business days and hours are Peru's (conventions/contracts.md §3).
BUSINESS_TIME_ZONE = 'America/Lima'

# JWT claims checked on every token (conventions/security.md §1).
JWT_ISSUER = 'comunity-town-api'
JWT_AUDIENCE = 'comunity-town-api'
JWT_LEEWAY_SECONDS = 5

# Migration state the deploy records and restores (system output, in English).
MIGRATION_ZERO = 'zero'
MIGRATION_IRREVERSIBLE = 'Migration {migration} cannot be reversed: fix forward.'
MIGRATION_IRREVERSIBLE_CODE = 'migration_irreversible'
MIGRATION_REVERTED = '{app_label} {before} → {after}'
NO_MIGRATIONS_REVERTED = 'No migrations reverted'
# The deploy tells "fix forward" (this code) from "rollback failed" (any other).
MIGRATION_IRREVERSIBLE_EXIT_CODE = 3
MIGRATION_STATE_HELP = (
    'Registra el estado de las migraciones o vuelve a uno registrado (deploy)'
)
RECORD_HELP = 'Imprime el estado actual en una línea JSON'
RESTORE_HELP = 'Vuelve al estado registrado e imprime lo revertido'
STATE_HELP = 'El estado que imprimió record'
