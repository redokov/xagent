# Диагностика версий файла для задачи 17 (фича 02): какие номера версий
# реально у файла, созданного ДобавитьФайл + СоздатьВерсиюФайла.
# Запуск: powershell.exe -NoProfile -File scripts\probe_file_versions.ps1
$connector = New-Object -ComObject "V83.COMConnector"
$conn = $connector.Connect("Srvr=localhost;Ref=dev_neirodoc_x;Usr=""Администратор"";Pwd=""")
if (-not $conn) { Write-Host "CONNECT FAILED"; exit 1 }

$query = $conn.NewObject("Query")
$query.Text = @"
ВЫБРАТЬ ПЕРВЫЕ 3
	Файлы.Ссылка КАК Ссылка,
	Файлы.Наименование КАК Наименование,
	Файлы.ТекущаяВерсияНомерВерсии КАК НомерТекущейВерсии,
	Файлы.ТекущаяВерсия КАК ТекущаяВерсия
ИЗ Справочник.Файлы КАК Файлы
ГДЕ Файлы.Наименование ПОДОБНО "e2e02_contract"
	ИЛИ Файлы.Наименование ПОДОБНО "e2e01_contract"
УПОРЯДОЧИТЬ ПО Файлы.ДатаСоздания УБЫВ
"@
$select = $query.Execute().Select()
while ($select.Next()) {
	Write-Host ("FILE: {0} | ТекущаяВерсияНомерВерсии = {1} | ТекущаяВерсия = {2}" -f $select.Наименование, $select.НомерТекущейВерсии, $select.ТекущаяВерсия)
	$qv = $conn.NewObject("Query")
	$qv.Text = "ВЫБРАТЬ ВерсииФайлов.НомерВерсии КАК НомерВерсии, ВерсииФайлов.Ссылка КАК Ссылка ИЗ Справочник.ВерсииФайлов КАК ВерсииФайлов ГДЕ ВерсииФайлов.Владелец = &Владелец УПОРЯДОЧИТЬ ПО ВерсииФайлов.НомерВерсии"
	$qv.SetParameter("Владелец", $select.Ссылка)
	$sv = $qv.Execute().Select()
	while ($sv.Next()) {
		Write-Host ("    VERSION: НомерВерсии={0} Ссылка={1}" -f $sv.НомерВерсии, $sv.Ссылка)
	}
}
$conn = $null
Write-Host "DONE"
