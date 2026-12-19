Проект на изучение кафки и для практики в кролике

Микросервисное банковское приложение на фастапи:
1. account микросервис 
   """Кафка консюмер вычитывает батч из топика ->  
   открывает транзакцию ->
   проверяет inbox_events ->
   проверяет статус счета, баланс, валюту ->
   обновляет балансы, записывает проводки, кладет в аутбокс ответ для оркестратора и события для сервиса нотификации и statement и закрывает транзакцию"""
   1. регистрация
   2. аккаунт пользователя
   3. счета пользователя 
   4. балансы в постгресе 
   5. финансовые проводки

2. transaction микросервис (микросервисы разделены для изучения transactional outbox, идемпотентности)
   """Получает http запрос от клиента ->  
   внутри одной постгрес транзакци заполняет основную таблицу и outbox ->
   фоновый воркер вычитывает из аутбокса и ставит событи в кафку, заполняет поле published_at ->
   сервис account получает событие и обрабатывает в соответствии со своей логикой -> 
   консюмер читает ответ из кафки -> 
   открывает постгрес транзакцию, делает смысловые записи в основные таблицы и в таблицу инбокс"""
   1. переводы между счетами и между клиентами 
   2. хранение статусов
   
3. notification микросервис
   """Получает transaction.completed от Kafka ->  
   проверяет inbox_events ->
   создаёт запись в notifications и notification_attempts ->
   кладет задачу в outbox_events, откуда Outbox Relay ставит её в кролика -> 
   celery worker отправляет сообщение на почту / в приложение -> 
   обновляет статус в notifications и делает запись в notification_attempts"""
   1. уведомления о поступлении средств 

4. statement микросервис
   """Пользователь запрашивает выписку ->  
   проверка idempotency_key или активного запроса ->  
   создаёт запись в аутбокс и в таблицу запросов на выписку (statement_requests) ->
   задача в кролике и будет обработана воркером селери -> 
   celery worker создает пдф (пдф помещается в хранилище и заполняется таблица statement)"""   
   1. формирование выписок и отчетов (пдф)

Основные используемые технологии:
- фастапи (для принятия внешних и интернал http-запросов)
- бд постгрес отдельная для разных микросервисов
- кликхаус для логов и последующей аналитики
- асинхронная алхимия
- пайдентик и пайдентик-сеттингс
- алембик для миграций
- кафка для общения между микросервисами (вместе с апи)
- кролик для фоновых задач
- celery для выполнения задач из кролика
- асимметричные jwt
- графана и прометеус
- тесты (покрытие тестами на всех уровнях)
- гит

* добавить везде логирование (логирование через кафку идет в кликхаус, сквозной correlation_id во всех событиях и логах)

Функционал:
- регистрация
- пдтверждение почты по ссылке в фоне
- аутентификация
- выход из аккаунта
- удаление аккаунта
- обновление jwt токена
- открытие и закрыти счета (закрытие невозможно при наличии незавершенной операции или при остатке средств на счете) с получением соответствующей выписки
- пополнение счетов
- переводы между счетами
- переводы третьим лицам
- история операций

Регистрация:

Клиент отправляет POST /auth/register с персональными данными, email и паролем -> 
Account Service валидирует входные данные -> 
проверяет формат email и пароля -> 
проверяет, что email ещё не зарегистрирован ->
хеширует пароль через Argon2id -> 
генерирует UUID пользователя ->
генерирует случайный токен подтверждения email -> 
сохраняет хэш токена -> 
в одной транзакции PostgreSQL создаёт пользователя со статусом PENDING_VERIFICATION, запись email_verification_tokens и Outbox-событие email.verification.requested -> 
коммитит транзакцию ->
Outbox Relay публикует событие в Kafka -> 
Notification Service получает событие -> 
проверяет event_id через Inbox -> 
создаёт уведомление со статусом PENDING и Outbox-задачу на отправку -> 
Outbox Relay Notification Service публикует задачу в RabbitMQ -> 
Celery Worker получает задачу -> 
формирует письмо со ссылкой подтверждения ->
отправляет письмо через почтового провайдера -> 
обновляет статус уведомления и записывает попытку отправки -> 
Account Service возвращает клиенту 201 Created и сообщает, что требуется подтверждение email.

Подтверждение email:

Клиент отправляет POST /auth/verify-email с токеном из письма -> 
Account Service хеширует токен -> 
находит соответствующую запись email_verification_tokens -> 
проверяет, что токен существует ->
проверяет срок действия токена -> 
проверяет, что used_at IS NULL ->
проверяет, что пользователь ещё не подтверждён -> 
в одной транзакции атомарно помечает токен использованным, устанавливает users.is_email_verified = true, меняет статус пользователя на ACTIVE, создаёт Outbox-событие user.email_verified -> 
коммитит транзакцию ->
Account Service возвращает клиенту успешный ответ.

Авторизация:

Клиент отправляет POST /auth/login с email и паролем -> 
Account Service валидирует входные данные -> 
по email находит пользователя -> 
получает хэш пароля -> 
проверяет пароль через Argon2id -> 
проверяет статус пользователя -> 
проверяет, что email подтверждён -> 
создаёт Access JWT с коротким сроком действия -> 
создаёт Refresh Token с более длительным сроком действия -> 
вычисляет хэш Refresh Token -> 
сохраняет хэш токена, user_id, created_at, expires_at в refresh_tokens -> 
коммитит транзакцию -> 
возвращает клиенту Access Token и Refresh Token (в HttpOnly Secure Cookie).

Обновление токенов:

Клиент отправляет POST /auth/refresh с Refresh Token -> 
Account Service получает токен -> 
вычисляет его хэш -> 
находит запись в refresh_tokens -> 
проверяет срок действия -> 
проверяет, что revoked_at IS NULL ->
проверяет, что used_at IS NULL -> 
проверяет статус пользователя ->
создаёт новый Access JWT -> 
создаёт новый Refresh Token -> 
вычисляет хэш нового Refresh Token -> 
в одной транзакции блокирует старую запись или выполняет атомарный условный UPDATE -> 
проверяет, что старый токен ещё не использован и не отозван -> 
устанавливает старому токену used_at ->
создаёт новую запись refresh_tokens -> 
коммитит транзакцию -> 
возвращает клиенту новую пару токенов.

Открытие банковского счёта:

Клиент отправляет POST /accounts с валютой -> 
Account Service проверяет Access JWT -> 
получает user_id -> 
находит пользователя -> 
проверяет статус ACTIVE -> 
проверяет подтверждение email -> 
проверяет возраст и ограничения продукта -> 
генерирует уникальный номер счёта -> 
в одной транзакции PostgreSQL создаёт bank_accounts с начальным balance = 0 и статусом ACTIVE -> 
создаёт Outbox-событие account.created -> 
коммитит транзакцию -> 
возвращает клиенту 201 Created с данными счёта -> 
Outbox Relay публикует событие в Kafka -> 
Notification Service получает событие -> 
создаёт уведомление и Outbox-задачу -> 
RabbitMQ передаёт задачу Celery Worker -> 
Celery Worker отправляет уведомление о создании счёта.

Внутреннее пополнение (имитация внесения денег):

Клиент отправляет POST /transactions/deposits с account_id, суммой, валютой и Idempotency-Key -> 
Transaction Service проверяет JWT ->
проверяет сумму и валюту -> 
проверяет наличие Idempotency-Key ->
нормализует запрос и вычисляет request_hash -> 
проверяет пару user_id + idempotency_key -> 
если ключ уже существует и request_hash совпадает, возвращает ранее созданную операцию -> 
если ключ существует, но request_hash отличается, возвращает 409 Conflict -> 
если ключ новый, в одной транзакции создаёт transaction со статусом PENDING и transaction_type = DEPOSIT, idempotency_keys и Outbox-событие deposit.requested -> 
коммитит транзакцию -> 
Outbox Relay публикует deposit.requested в Kafka ->
Account Service получает событие -> 
проверяет Inbox -> 
проверяет существование счёта -> 
проверяет владельца, статус счёта и валюту ->
проверяет положительную сумму -> 
в одной транзакции блокирует счёт или выполняет атомарное обновление -> 
увеличивает баланс на сумму пополнения -> 
создаёт ledger_transactions -> 
создаёт ledger_entries с положительной суммой -> 
создаёт Inbox-запись -> 
создаёт Outbox-событие deposit.completed -> 
коммитит транзакцию -> 
Outbox Relay публикует deposit.completed в Kafka -> 
Transaction Service получает событие ->
проверяет Inbox -> 
меняет статус операции на COMPLETED -> 
сохраняет completed_at -> 
коммитит транзакцию -> 
Notification Service получает deposit.completed -> 
создаёт уведомление и Outbox-задачу -> 
RabbitMQ передаёт задачу Celery Worker -> 
Celery Worker отправляет уведомление о пополнении -> 
Statement Service получает deposit.completed -> 
проверяет Inbox -> 
добавляет операцию в account_operations -> 
коммитит транзакцию -> 
клиент получает актуальный статус через Transaction Service.

Внутренний перевод между счетами:

Клиент отправляет POST /transactions/transfers с source_account_id, destination_account_id, суммой, валютой и Idempotency-Key -> 
Transaction Service проверяет JWT -> 
получает user_id -> 
проверяет идентификаторы счетов, сумму, валюту и Idempotency-Key -> 
нормализует запрос и вычисляет request_hash -> 
проверяет пару user_id + idempotency_key ->
если ключ уже существует и request_hash совпадает, возвращает ранее созданную операцию -> 
если ключ существует, но request_hash отличается, возвращает 409 Conflict -> 
если ключ новый, в одной транзакции создаёт transaction со статусом PENDING и transaction_type = TRANSFER -> 
создаёт idempotency_keys -> 
создаёт Outbox-событие transfer.requested -> 
коммитит транзакцию -> 
Outbox Relay публикует transfer.requested в Kafka -> 
Account Service получает событие -> 
проверяет Inbox -> 
проверяет существование обоих счетов -> 
проверяет статус обоих счетов -> 
проверяет, что исходный счёт принадлежит инициатору -> 
проверяет валюту обоих счетов -> 
проверяет доступный баланс -> 
начинает локальную транзакцию ->
блокирует обе записи счетов в стабильном порядке -> 
повторно проверяет доступный баланс -> 
уменьшает баланс исходного счёта -> 
увеличивает баланс целевого счёта на ту же сумму -> 
создаёт ledger_transactions с типом TRANSFER_DEBIT / TRANSFER_CREDIT -> 
создаёт ledger_entries с отрицательной суммой для исходного счёта -> 
создаёт ledger_entries с положительной суммой для целевого счёта -> 
создаёт Inbox-запись -> 
создаёт Outbox-событие transfer.completed -> 
коммитит транзакцию -> 
Outbox Relay публикует transfer.completed в Kafka -> 
Transaction Service получает событие ->
проверяет Inbox -> 
обновляет transaction.status = COMPLETED и completed_at -> 
коммитит транзакцию -> 
Notification Service получает transfer.completed -> 
создаёт уведомление и Outbox-задачу -> 
RabbitMQ передаёт задачу Celery Worker -> 
Celery Worker отправляет уведомление ->
Statement Service получает transfer.completed -> 
проверяет Inbox ->
создаёт запись списания для исходного счёта и запись зачисления для целевого счёта в account_operations.

Отказ внутреннего перевода:

Account Service обнаруживает, что перевод выполнить нельзя -> 
не изменяет балансы и не создаёт ledger-записи -> 
сохраняет Inbox ->
создаёт Outbox-событие transfer.rejected с причиной отказа -> 
публикует событие в Kafka -> 
Transaction Service получает событие -> 
обновляет статус транзакции на REJECTED и сохраняет failure_reason -> 
Notification Service получает событие -> 
создаёт уведомление и отправляет его через RabbitMQ и Celery.

Запрос выписки:

Клиент отправляет POST /statements с account_id, period_start, period_end и форматом -> 
Statement Service проверяет JWT -> 
получает user_id -> 
проверяет корректность периода -> 
проверяет допустимую продолжительность периода -> 
проверяет право пользователя на получение выписки через Account Service -> 
в одной транзакции создаёт statement_requests со статусом PENDING -> 
создаёт Outbox-событие statement.generation_requested -> 
коммитит транзакцию -> 
Outbox Relay публикует задачу в RabbitMQ -> 
Celery Worker Statement Service получает задачу -> 
проверяет статус запроса -> 
меняет статус на PROCESSING ->
создаёт запись statement_generation_attempts -> 
получает операции из account_operations за нужный период -> 
сортирует операции по времени ->
формирует PDF -> 
сохраняет файл в файловом хранилище или Docker volume -> 
в одной транзакции создаёт запись statements -> 
сохраняет request_id, storage_path, file_name, file_format -> 
меняет statement_requests.status на COMPLETED -> 
создаёт Outbox-событие statement.generation_completed (со ссылкой/метаданными файла, без передачи самого PDF в брокер) -> 
коммитит транзакцию ->
Outbox Relay публикует событие в Kafka -> 
Notification Service получает событие -> 
создаёт уведомление и Outbox-задачу -> 
RabbitMQ передаёт задачу Celery Worker -> 
Celery Worker отправляет пользователю уведомление со ссылкой на PDF (или скачивает из общего хранилища и прикрепляет к письму).

Закрытие счёта:

Клиент отправляет POST /accounts/{account_id}/close -> 
Account Service проверяет JWT -> 
получает user_id -> 
находит счёт -> 
проверяет владельца -> 
проверяет статус счёта -> 
проверяет, что balance = 0 ->
проверяет отсутствие незавершённых операций -> 
в одной транзакции меняет статус счёта на CLOSED -> 
устанавливает closed_at -> 
создаёт Outbox-событие account.closed -> 
коммитит транзакцию -> 
Outbox Relay публикует событие в Kafka -> 
Statement Service получает событие -> 
проверяет Inbox -> 
при необходимости фиксирует дату закрытия счёта в своей проекции -> 
Notification Service получает account.closed и отправляет уведомление о закрытии счёта.

Выход пользователя из системы:

Клиент отправляет POST /auth/logout с Refresh Token -> 
Account Service получает токен -> 
вычисляет его хэш -> 
находит запись в refresh_tokens -> 
проверяет, что токен принадлежит текущему пользователю -> 
проверяет, что токен ещё не отозван (revoked_at IS NULL) -> 
в транзакции устанавливает revoked_at ->
коммитит транзакцию ->
возвращает успешный ответ -> 
клиент удаляет Refresh Token из Cookie и прекращает использовать Access Token -> 
Access JWT остаётся действительным до истечения срока действия.

SQLA модели в проекте:
Для микросервиса account:
1. users:
   - id: UUID, PK
   - name: VARCHAR, NOT NULL
   - patronymic: VARCHAR, NULLABLE
   - surname: VARCHAR, NOT NULL
   - hashed_password: VARCHAR, NOT NULL
   - dob (date of birthday): DATE, NOT NULL (счёт не открывается, если не клиент не достиг определенного возраста)
   - address: TEXT, NOT NULL
   - email: VARCHAR, NOT NULL, UNIQUE
   - is_email_verified: BOOLEAN, NOT NULL (по умолчанию FALSE) 
   - passport_series: VARCHAR(4), NOT NULL (вместе с passport_number должны быть UNIQUE)
   - passport_number: VARCHAR(6), NOT NULL
   - telephone: VARCHAR(20), UNIQUE (формат E.164)
   - status: VARCHAR (ACTIVE, BLOCKED, PENDING_VERIFICATION, pydantic)
   - created_at: TIMESTAMPTZ, NOT NULL, DEFAULT now()

2. модель refresh_tokens * индекс на user_id:
   - id: UUID, PK
   - user_id: UUID, NOT NULL, FK на users.id
   - token_hash: VARCHAR, NOT NULL, UNIQUE
   - created_at: TIMESTAMPTZ, NOT NULL, DEFAULT now()
   - used_at: TIMESTAMPTZ, NULLABLE
   - revoked_at: TIMESTAMPTZ, NULLABLE
   - expires_at: TIMESTAMPTZ, NOT NULL
   
3. модель email_verification_tokens * индекс на user_id:
   - id: UUID, PK
   - user_id: UUID, NOT NULL, FK на users.id
   - token_hash: VARCHAR, NOT NULL, UNIQUE
   - created_at: TIMESTAMPTZ, NOT NULL, DEFAULT now()
   - used_at: TIMESTAMPTZ, NULLABLE
   - expires_at: TIMESTAMPTZ, NOT NULL

4. bank_accounts * индексы на owner_id, status:
   - id: UUID, PK
   - account_number: VARCHAR(20), NOT NULL, UNIQUE
   - balance: NUMERIC(19, 4), NOT NULL, DEFAULT 0
   - status: VARCHAR (ACTIVE, FROZEN, CLOSED, Pydantic)
   - owner_id: UUID, NOT NULL, FK на users.id
   - currency: VARCHAR(3), NOT NULL
   - created_at: TIMESTAMPTZ, NOT NULL, DEFAULT now()
   - closed_at: TIMESTAMPTZ, NULLABLE

5. ledger_transactions:
   - id: UUID, PK
   - reference_id: UUID, NOT NULL, UNIQUE
   - operation_type: VARCHAR, NOT NULL (TRANSFER_DEBIT, TRANSFER_CREDIT, TRANSFER_REFUND, DEPOSIT, WITHDRAWAL)
   - status: VARCHAR, NOT NULL (POSTED, REVERSED)
   - created_at: TIMESTAMPTZ, NOT NULL, DEFAULT now()

6. ledger_entries * индексы на transaction_id, account_id:
   - id: UUID, PK
   - transaction_id: UUID, NOT NULL, FK на ledger_transactions.id
   - account_id: UUID, NOT NULL, FK на bank_accounts.id
   - amount: NUMERIC(19, 4), NOT NULL, CHECK(amount != 0)
   - created_at: TIMESTAMPTZ, NOT NULL, DEFAULT now()

7. outbox_events * частичный индекс (created_at) WHERE published_at IS NULL (нужен, чтобы точно отправить сообщения в сервис нотификации и statement атомарно с изменением балансов в постгресе):
   - id: UUID, PK
   - aggregate_id: UUID, NOT NULL (ID операции, которая ставится в очередь Kafka вместе с записью информации о транзакции в бд)
   - correlation_id: UUID, NOT NULL 
   - event_type: VARCHAR, NOT NULL (валидация на уровне Pydantic)
   - payload: JSONB 
   - created_at: TIMESTAMPTZ (DEFAULT now())
   - published_at: TIMESTAMPTZ, NULLABLE (время фактической отправки в Kafka, заполняется не сразу)
   - retry_count: INT, NOT NULL, DEFAULT 0 (количество попыток)

8. inbox_events (чтобы не обработать повторно):
   - event_id: UUID, PK
   - event_type: VARCHAR, NOT NULL
   - processed_at: TIMESTAMPTZ, NOT NULL, DEFAULT now()

Для микросервиса transaction:
1. transaction * индексы на source_account_id, destination_account_id, status:
   - id: UUID, PK
   - transaction_type: VARCHAR, NOT NULL (DEPOSIT, TRANSFER, валидация в Pydantic) 
   - source_account_id: UUID, NULLABLE (ID счета, с которого переводятся средства; NULL при пополнении DEPOSIT, при TRANSFER не может быть равен destination_account_id)
   - destination_account_id: UUID, NOT NULL (ID счета, на который переводятся средства)
   - amount: NUMERIC(19, 4), CHECK(amount > 0)
   - currency: VARCHAR(3), NOT NULL
   - status: VARCHAR, NOT NULL (валидация в Pydantic PENDING, PROCESSING, COMPLETED, REJECTED)
   - created_at: TIMESTAMPTZ, NOT NULL, DEFAULT now()
   - updated_at: TIMESTAMPTZ, NOT NULL, DEFAULT now()
   - completed_at: TIMESTAMPTZ, NULLABLE (заполняется при переходе в конечные статусы (COMPLETED, REJECTED))
   - failure_reason: TEXT, NULLABLE

2. idempotency_key * индекс на expires_at:
   - id: UUID, PK
   - user_id: UUID, NOT NULL
   - idempotency_key: VARCHAR, NOT NULL (в паре с user_id должны быть UNIQUE)
   - request_hash: VARCHAR, NOT NULL (SHA-256 хэш параметров запроса)
   - transaction_id: UUID, NOT NULL, FK на transaction.id
   - created_at: TIMESTAMPTZ, NOT NULL, DEFAULT now()
   - expires_at: TIMESTAMPTZ, NOT NULL

3. outbox_events * частичный индекс (created_at) WHERE published_at IS NULL:
   - id: UUID, PK
   - aggregate_id: UUID, NOT NULL (ID операции, которая ставится в очередь Kafka вместе с записью информации о транзакции в бд)
   - correlation_id: UUID, NOT NULL
   - event_type: VARCHAR, NOT NULL (валидация на уровне Pydantic)
   - payload: JSONB 
   - created_at: TIMESTAMPTZ (DEFAULT now())
   - published_at: TIMESTAMPTZ, NULLABLE (время фактической отправки в Kafka, заполняется не сразу)
   - retry_count: INT, NOT NULL, DEFAULT 0 (количество попыток)

4. inbox_events:
   - event_id: UUID, PK
   - event_type: VARCHAR, NOT NULL
   - processed_at: TIMESTAMPTZ, NOT NULL, DEFAULT now()

Для микросервиса notification:
1. notifications * индекс на user_id:
   - id: UUID, PK
   - user_id: UUID, NOT NULL (ID получателя уведомления)
   - event_id: UUID, NOT NULL, UNIQUE (ID исходного события Kafka)
   - notification_type: VARCHAR (EMAIL / IN_APP, но ограничение не на уровне бд а на уровне Pydantic)
   - subject: VARCHAR, NULLABLE (тема для IN_APP не обязательна)
   - content: VARCHAR, NOT NULL (содержание уведомления)
   - status: VARCHAR, NOT NULL (PENDING / SENT / FAILED, ограничение не на уровне бд а на уровне Pydantic)
   - created_at: TIMESTAMPTZ, NOT NULL (время создания, DEFAULT now())
   - sent_at: TIMESTAMPTZ, NULLABLE (время отправки)

2. notification_attempts:
   - id: UUID, PK
   - notification_id: UUID, NOT NULL, FK на notifications.id (UNIQUE в паре с attempt_number)
   - attempt_number: INT, NOT NULL (номер попытки отправки сообщения)
   - status: VARCHAR, NOT NULL (SUCCESS / FAILED)
   - error_message: TEXT, NULLABLE
   - attempted_at: TIMESTAMPTZ, NOT NULL (время совершения попытки отправки уведомления, DEFAULT now())

3. outbox_events * частичный индекс (created_at) WHERE published_at IS NULL:
   - id: UUID, PK
   - aggregate_id: UUID, NOT NULL (ID уведомления, которое ставится в очередь rabbitmq вместе с записью в бд)
   - correlation_id: UUID, NOT NULL
   - event_type: VARCHAR, NOT NULL (валидация на уровне Pydantic)
   - payload: JSONB 
   - created_at: TIMESTAMPTZ (DEFAULT now())
   - published_at: TIMESTAMPTZ, NULLABLE (время фактической отправки в RabbitMQ, заполняется не сразу)
   - retry_count: INT, NOT NULL, DEFAULT 0 (количество попыток)

4. inbox_events:
   - event_id: UUID, PK
   - event_type: VARCHAR, NOT NULL
   - processed_at: TIMESTAMPTZ, NOT NULL, DEFAULT now()

Для микросервиса statement:
1. account_operations * составной индекс на (account_id, occurred_at):
   - id: UUID, PK
   - event_id: UUID, NOT NULL, UNIQUE (ID исходного события Кафка — используется для идемпотентной записи проекции операций при потреблении событий из Kafka) 
   - account_id: UUID, NOT NULL
   - transaction_id: UUID, NOT NULL
   - operation_type: VARCHAR, NOT NULL (TRANSFER / DEPOSIT / WITHDRAWAL / REFUND — заполняется при получении события из Kafka для отображения типа операции в PDF-выписке)
   - amount: NUMERIC(19,4), NOT NULL
   - currency: VARCHAR(3), NOT NULL
   - balance_after: NUMERIC(19,4), NULLABLE
   - description: TEXT, NULLABLE
   - occurred_at: TIMESTAMPTZ, NOT NULL (время фактической операции)
   - received_at: TIMESTAMPTZ, NOT NULL, DEFAULT now() (Время получения события)

2. statement_requests * индексы на user_id, account_id, status:
   - id: UUID, PK
   - user_id: UUID, NOT NULL
   - account_id: UUID, NOT NULL
   - period_start: TIMESTAMPTZ, NOT NULL
   - period_end: TIMESTAMPTZ, NOT NULL
   - file_format: VARCHAR, NOT NULL (PDF, CSV — валидация в Pydantic)
   - status: VARCHAR, NOT NULL (PENDING, PROCESSING, COMPLETED, FAILED — валидация в Pydantic)
   - created_at: TIMESTAMPTZ, NOT NULL, DEFAULT now()
   - completed_at: TIMESTAMPTZ, NULLABLE

3. statement_generation_attempts:
   - id: UUID, PK
   - request_id: UUID, NOT NULL, FK на statement_requests.id (UNIQUE в паре с attempt_number)
   - attempt_number: INT, NOT NULL
   - status: VARCHAR, NOT NULL (SUCCESS, FAILED)
   - error_message: TEXT, NULLABLE
   - attempted_at: TIMESTAMPTZ, NOT NULL, DEFAULT now()
   
4. statements:
   - id: UUID, PK
   - request_id: UUID, NOT NULL, UNIQUE, FK на statement_requests.id]
   - file_name: VARCHAR, NOT NULL (название PDF)
   - storage_path: TEXT, NOT NULL (путь к файлу в хранилище)
   - file_format: VARCHAR, NOT NULL
   - created_at: TIMESTAMPTZ, NOT NULL, DEFAULT now()
   - expires_at: TIMESTAMPTZ, NULLABLE
   
5. outbox_events * частичный индекс (created_at) WHERE published_at IS NULL:
   - id: UUID, PK
   - aggregate_id: UUID, NOT NULL (ID запроса на выписку statement_requests.id, который ставится в очередь rabbitmq/kafka вместе с записью в бд) 
   - correlation_id: UUID, NOT NULL
   - event_type: VARCHAR, NOT NULL (валидация на уровне Pydantic)
   - payload: JSONB 
   - created_at: TIMESTAMPTZ (DEFAULT now())
   - published_at: TIMESTAMPTZ, NULLABLE (время фактической отправки в RabbitMQ/Kafka, заполняется не сразу)
   - retry_count: INT, NOT NULL, DEFAULT 0 (количество попыток)
   
6. inbox_events:
   - event_id: UUID, PK
   - event_type: VARCHAR, NOT NULL
   - processed_at: TIMESTAMPTZ, NOT NULL, DEFAULT now()







