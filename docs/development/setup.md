# Окружение и запуск

Запускайте команды из каталога, где лежат `Cargo.toml`, `Cargo.lock` и
`justfile`. При первом запуске нужен доступ к серверам Rust, реестру
зависимостей и GitHub для загрузки закреплённой версии TaleAxis Engine.

## Минимум для запуска окна

Нужны Rustup и системный компоновщик. На macOS установите Command Line
Tools для Xcode, на Windows — Build Tools с инструментами C++ и Windows SDK.
На macOS с Homebrew можно установить Rustup и добавить Cargo в путь поиска.

```sh
brew install rustup
export PATH="$(brew --prefix rustup)/bin:$PATH"
```

Команда `export` действует в текущем терминале. Если после его перезапуска
оболочка снова не находит `cargo`, добавьте строку с `export` в настройки
оболочки, например в `~/.zshrc` для zsh.

Файл `rust-toolchain.toml` выбирает версию Rust, Clippy, rustfmt и
`llvm-tools-preview`. Установите инструменты из этого файла и запустите
клиент с закреплёнными версиями зависимостей.

```sh
rustup toolchain install --no-self-update
cargo run --locked -p taleaxis-client
```

Окно TaleAxis Tabletop с версией приложения — ожидаемый результат на этапе 0.
Закройте его, чтобы вернуться к приглашению терминала. На машине без
дисплея используйте `cargo run --locked -p taleaxis-client -- --smoke-test`.

## Полное окружение

Для скриптов проекта требуется Python 3.11 или новее с модулем `tomllib`.
Проверьте `python --version` в Windows или `python3 --version` на остальных
платформах. Для установки just и других инструментов понадобится mise.
На macOS установите Python и mise через Homebrew.

```sh
brew install python mise
```

Для Ubuntu 24.04 используйте те же системные пакеты, что и в CI.

```sh
sudo apt-get install g++ pkg-config libx11-dev libasound2-dev libudev-dev libxkbcommon-x11-0
```

Сначала прочитайте `mise.toml`. Выполняйте `mise trust` только в проверенной
копии проекта. Установка займёт больше времени, если часть инструментов
придётся собирать из исходного кода.

```sh
mise trust
mise install
mise exec -- just setup
mise exec -- just check
```

В этом руководстве команды сокращены до `just check` и `just dev`.
Если mise не активирован в оболочке, используйте префикс
`mise exec --` перед каждой из них.

## Большие файлы

Прежде чем добавлять или загружать модели, текстуры и аудио, установите
Git LFS и выполните `git lfs install --local` в репозитории.
В `.gitattributes` правила LFS охватывают файлы `.glb`, `.blend`, `.ktx2`
и `.wav` внутри `assets/`. Проверить список можно через `git lfs ls-files`.
Для запуска пустой сцены LFS не требуется.

## Если запуск не удался

| Признак | Что проверить |
| --- | --- |
| Оболочка не находит Cargo | Путь к Rustup и вывод `cargo --version` в текущем терминале |
| Cargo требует обновить `Cargo.lock` | Сравните изменения манифестов и файла блокировки. При намеренном изменении зависимостей обновите их вместе |
| Окно работает, а тесты запрашивают ещё пакеты | Выполните `cargo fetch --locked` при наличии сети. Тестам нужны дополнительные зависимости |
| Проверка без окна проходит, но нет изображения | Запустите `just dev` с доступом к дисплею и проверьте сообщения Bevy о графическом адаптере |
