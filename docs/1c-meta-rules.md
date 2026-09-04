# Шпаргалка XML метаданных 1С (точные шаблыны)

Все расширения: `src/cfe/neurodoc-summary/`. Platform 8.5.4, version="2.22".

## NumberQualifiers (число)

Правильно `<Digits>` — НЕ `<Precision>`:

```xml
<Type>
    <v8:Type>xs:decimal</v8:Type>
    <v8:NumberQualifiers>
        <v8:Digits>10</v8:Digits>
        <v8:FractionDigits>0</v8:FractionDigits>
        <v8:AllowedSign>Any</v8:AllowedSign>
    </v8:NumberQualifiers>
</Type>
```

## String

```xml
<Type>
    <v8:Type>xs:string</v8:Type>
    <v8:StringQualifiers>
        <v8:Length>0</v8:Length>
        <v8:AllowedLength>Variable</v8:AllowedLength>
    </v8:StringQualifiers>
</Type>
```

## DateTime

```xml
<Type>
    <v8:Type>xs:dateTime</v8:Type>
    <v8:DateQualifiers>
        <v8:DateFractions>DateTime</v8:DateFractions>
    </v8:DateQualifiers>
</Type>
```

## EventSubscription Source (событие объекта)

Формат `cfg:BusinessProcessObject.Имя` (объект, не конф:BusinessProcess):

```xml
<Source>
    <v8:Type>cfg:BusinessProcessObject.Согласование</v8:Type>
</Source>
<Event>BeforeWrite</Event>
<Handler>CommonModule.НейроРезюмеСервер.ПередЗаписьюСогласования</Handler>
```

## ScheduledJob расписание

Расписание хранится в соседнем `Ext/Schedule.xml`, не встроено в .xml объекта. Шаблон:
RepeatPeriodInDay="1800" = 30 минут (мин).

## Resource / Attribute / Dimension (регист сведений)

`<Resource>` и `<Attribute>` — оба допустимы для регистра сведений; `<Dimension>` для измерений. Обязательно `<Properties><Name>...`:

```xml
<Resource uuid="...">
    <Properties>
        <Name>Ошибка</Name>
        <Synonym>
            <v8:item>
                <v8:lang>ru</v8:lang>
                <v8:content>Текст ошибки</v8:content>
            </v8:item>
        </Synonym>
        <Comment/>
        <Type>...</Type>
    </Properties>
</Resource>
```

## Constant

```xml
<Constant uuid="...">...</Constant>
```

В `Configuration.xml <ChildObjects>`: `<Constant>НейроРезюмеNeuronirURL</Constant>` (строка без uuid).
