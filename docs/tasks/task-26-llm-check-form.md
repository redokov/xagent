# Task 26 — Форма настроек: группа/кнопка/декорация/команда + обработчик (D-4, D-5)

Фаза 2 плана. Дизайн — читать ТОЛЬКО D-4, D-5 и edge case «повторное нажатие».

## Файлы

1. `src/cfe/neurodoc-summary/CommonForms/НейроРезюмеНастройки/Ext/Form.xml`
2. `src/cfe/neurodoc-summary/CommonForms/НейроРезюмеНастройки/Ext/Form/Module.bsl`

## Правка 1: Form.xml — обернуть OpenAIModelInput (id 18) в группу с кнопкой

Через `scripts/apply_bsl_edits.py`. `find` (точный фрагмент, отступы — 8 табов перед `<InputField`, внутри 9/10; сверь байты с файлом):

```
								<InputField name="OpenAIModelInput" id="18">
									<DataPath>OpenAIModel</DataPath>
									<Title>
										<v8:item>
											<v8:lang>ru</v8:lang>
											<v8:content>Модель OpenAI</v8:content>
										</v8:item>
									</Title>
									<Width>30</Width>
									<AutoMaxWidth>false</AutoMaxWidth>
									<ContextMenu name="OpenAIModelInputContextMenu" id="19"/>
									<ExtendedTooltip name="OpenAIModelInputExtendedTooltip" id="20"/>
								</InputField>
```

`replace` — та же группа с горизонтальной раскладкой, кнопкой и декорацией ПОД группой (все id уникальны; 28..33, старший существующий id = 27):

```
								<UsualGroup name="GroupOpenAICheck" id="28">
									<Group>Horizontal</Group>
									<Representation>None</Representation>
									<ShowTitle>false</ShowTitle>
									<ExtendedTooltip name="GroupOpenAICheckExtendedTooltip" id="31"/>
									<ChildItems>
										<InputField name="OpenAIModelInput" id="18">
											<DataPath>OpenAIModel</DataPath>
											<Title>
												<v8:item>
													<v8:lang>ru</v8:lang>
													<v8:content>Модель OpenAI</v8:content>
												</v8:item>
											</Title>
											<Width>30</Width>
											<AutoMaxWidth>false</AutoMaxWidth>
											<ContextMenu name="OpenAIModelInputContextMenu" id="19"/>
											<ExtendedTooltip name="OpenAIModelInputExtendedTooltip" id="20"/>
										</InputField>
										<Button name="CheckConnectionButton" id="29">
											<Type>UsualButton</Type>
											<CommandName>Form.Command.ПроверитьПодключение</CommandName>
											<Title>
												<v8:item>
													<v8:lang>ru</v8:lang>
													<v8:content>Проверить подключение</v8:content>
												</v8:item>
											</Title>
											<ExtendedTooltip name="CheckConnectionButtonExtendedTooltip" id="32"/>
										</Button>
									</ChildItems>
								</UsualGroup>
								<Decoration name="ConnectionIndicator" id="30">
									<Type>Decoration</Type>
									<Kind>Label</Kind>
									<Title>
										<v8:item>
											<v8:lang>ru</v8:lang>
											<v8:content></v8:content>
										</v8:item>
									</Title>
									<ExtendedTooltip name="ConnectionIndicatorExtendedTooltip" id="33"/>
								</Decoration>
```

## Правка 2: Form.xml — новая команда формы

`find`: `</Commands>` (единственное вхождение). `replace`:

```
	<Command name="ПроверитьПодключение" id="2">
		<Title>
			<v8:item>
				<v8:lang>ru</v8:lang>
				<v8:content>Проверить подключение</v8:content>
			</v8:item>
		</Title>
		<Action>ПроверитьПодключение</Action>
	</Command>
</Commands>
```

## Правка 3: Form/Module.bsl — обработчик (D-5)

`find`:

```
	СохранитьНастройкиНаСервере();
	Сообщить("Настройки сохранены.")

КонецПроцедуры
```

`replace` = тот же фрагмент + следующее (цвета: стилевых `ХорошоеСостояниеТекст`/`ПлохоеСостояниеТекст` в конфигурации НЕТ — проверено grep по `src/cf/StyleItems`; расширение стили не создаёт → fallback web-цвета, D-5):

```bsl

&НаКлиенте
Процедура ПроверитьПодключение(Команда)

	// D-5: блокируем повторное нажатие до завершения вызова.
	Элементы.CheckConnectionButton.Доступность = Ложь;
	Элементы.ConnectionIndicator.Заголовок = "Проверка…";
	Результат = ПроверитьПодключениеНаСервере();
	Элементы.CheckConnectionButton.Доступность = Истина;
	Элементы.ConnectionIndicator.Заголовок = Результат.Сообщение;
	// Стилевые цвета ХорошоеСостояниеТекст/ПлохоеСостояниеТекст в конфигурации
	// отсутствуют (grep src/cf/StyleItems) — fallback на web-цвета (D-5).
	Элементы.ConnectionIndicator.ЦветТекстаЗаголовка =
		?(Результат.Успех, WebЦвета.Зелёный, WebЦвета.Красный);

КонецПроцедуры

&НаСервере
Функция ПроверитьПодключениеНаСервере()

	Возврат НейроРезюмеСервер.ПроверитьПодключениеOpenAI(OpenAIURL, OpenAIKey, OpenAIModel);

КонецФункции
```

## Проверка (гейты, ДО загрузки в базу)

1. `python3 scripts/pre_load_validate.py` — exit 0.
2. `python3 -c "import xml.dom.minidom,io; xml.dom.minidom.parse(r'src/cfe/neurodoc-summary/CommonForms/НейроРезюмеНастройки/Ext/Form.xml')"` — XML синтаксически валиден.
3. `grep -c "id=\"28\"\|id=\"29\"\|id=\"30\"" <Form.xml>` — 3 (уникальность id можно проверить python-скриптом по `\bid="N"`).
4. MCP `bsl-ls` → `bsl_analyze` на каталог `.../CommonForms/НейроРезюмеНастройки` — 0 Error.
5. Целостность файлов: оба файла остаются CRLF (не CRCRLF, не LF), BOM на месте; Form.xml было 235 строк — после правки ~270; Module.bsl формы было 45 строк — после правки ~70. Большой скачок строк (>x2) = порча, откат (`git checkout -- <файл>`) и повтор бинарно-безопасно.

## Результат агенту

Статусы всех apply_bsl_edits операций, exit-коды проверок 1-2, сводка bsl_analyze. Не пересказывать.
