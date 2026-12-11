#include "SynapseStudioPlugin.h"

#include <QCheckBox>
#include <QComboBox>
#include <QDesktopServices>
#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QFormLayout>
#include <QGridLayout>
#include <QGroupBox>
#include <QHBoxLayout>
#include <QIcon>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QLabel>
#include <QLineEdit>
#include <QProcess>
#include <QPushButton>
#include <QRegularExpression>
#include <QScrollArea>
#include <QSpinBox>
#include <QTcpSocket>
#include <QUrl>
#include <QVBoxLayout>

namespace {

const QString kDataDir = QStringLiteral( "C:/ProgramData/DigiAgent" );
const QString kProgDir = QStringLiteral( "C:/Program Files/DigiAgent" );
const QString kRepoPatchDir = QStringLiteral( "C:/synapse/core-patches" );
const QString kPayloadDir = QStringLiteral( "//192.168.1.50/public/Synapse/4-Auto-Updater/Payload" );

const QString kLiveQss = kDataDir + QStringLiteral( "/custom_theme.qss" );
const QString kLiveLayout = kDataDir + QStringLiteral( "/toolbar_layout.json" );
const QString kLiveClientCfg = kDataDir + QStringLiteral( "/client_config.json" );
const QString kStudioExe = kProgDir + QStringLiteral( "/SynapseAgent.exe" );
const QString kMasterExe = kProgDir + QStringLiteral( "/digiagent-master.exe" );

struct FeatureInfo
{
	const char* key;
	const char* label;
};

const FeatureInfo kFeatures[] = {
	{ "ComputerMonitoring", "Monitor" },
	{ "RemoteAccess", "Remote" },
	{ "FreezeScreen", "Freeze" },
	{ "TimedLock", "Timer" },
	{ "PowerOn", "Power on" },
	{ "Reboot", "Reboot" },
	{ "PowerDown", "Power off" },
	{ "LogIn", "Log in" },
	{ "LogOff", "Log off" },
	{ "TextMessage", "Message" },
	{ "StartApplication", "Launch" },
	{ "Distribute", "Distribute" },
	{ "Demo", "Demo" },
	{ "Collect", "Collect" },
	{ "Screenshot", "Screenshot" },
	{ "OpenWebsite", "Website" },
};

QString readTextFile( const QString& path )
{
	QFile f( path );
	if( !f.open( QIODevice::ReadOnly | QIODevice::Text ) )
	{
		return {};
	}
	return QString::fromUtf8( f.readAll() );
}

bool writeTextFile( const QString& path, const QString& content )
{
	QFileInfo info( path );
	QDir().mkpath( info.absolutePath() );
	QFile f( path );
	if( !f.open( QIODevice::WriteOnly | QIODevice::Text | QIODevice::Truncate ) )
	{
		return false;
	}
	const QByteArray bytes = content.toUtf8();
	const bool ok = f.write( bytes ) == bytes.size();
	f.close();
	return ok;
}

int extractPx( const QString& block, const QString& prop, int fallback )
{
	const QRegularExpression re(
		QStringLiteral( "(?:^|[\\s;])" ) + QRegularExpression::escape( prop ) + QStringLiteral( "\\s*:\\s*(\\d+)px" ) );
	const auto m = re.match( block );
	return m.hasMatch() ? m.captured( 1 ).toInt() : fallback;
}

QStringList defaultOrder()
{
	return {
		QStringLiteral( "ComputerMonitoring" ),
		QStringLiteral( "separator" ),
		QStringLiteral( "RemoteAccess" ),
		QStringLiteral( "FreezeScreen" ),
		QStringLiteral( "TimedLock" ),
		QStringLiteral( "separator" ),
		QStringLiteral( "PowerOn" ),
		QStringLiteral( "Reboot" ),
		QStringLiteral( "PowerDown" ),
		QStringLiteral( "separator" ),
		QStringLiteral( "LogIn" ),
		QStringLiteral( "LogOff" ),
		QStringLiteral( "separator" ),
		QStringLiteral( "TextMessage" ),
		QStringLiteral( "separator" ),
		QStringLiteral( "StartApplication" ),
		QStringLiteral( "Distribute" ),
	};
}

} // namespace

SynapseStudioPage::SynapseStudioPage( QWidget* parent )
	: ConfigurationPage( parent )
{
	setWindowTitle( QStringLiteral( "Synapse Studio" ) );

	QString iconPath = kDataDir + QStringLiteral( "/synapse-emblem.png" );
	if( !QFile::exists( iconPath ) )
	{
		iconPath = kProgDir + QStringLiteral( "/synapse-emblem.png" );
	}
	if( QFile::exists( iconPath ) )
	{
		setWindowIcon( QIcon( iconPath ) );
	}

	auto* rootLayout = new QVBoxLayout( this );
	rootLayout->setContentsMargins( 0, 0, 0, 0 );

	auto* scroll = new QScrollArea( this );
	scroll->setWidgetResizable( true );
	scroll->setFrameShape( QFrame::NoFrame );
	rootLayout->addWidget( scroll );

	auto* container = new QWidget( scroll );
	auto* mainLayout = new QVBoxLayout( container );
	mainLayout->setContentsMargins( 8, 8, 12, 12 );
	mainLayout->setSpacing( 12 );
	scroll->setWidget( container );

	// Hero Launch Card
	auto* heroBox = new QGroupBox( container );
	heroBox->setObjectName( QStringLiteral( "synapseStudioHero" ) );
	heroBox->setStyleSheet( QStringLiteral(
		"QGroupBox#synapseStudioHero { background-color: #111518; border: 1px solid #2A3139; border-radius: 8px; padding: 10px; }" ) );
	auto* heroLayout = new QHBoxLayout( heroBox );
	heroLayout->setContentsMargins( 12, 10, 12, 10 );

	auto* heroTextLayout = new QVBoxLayout();
	auto* heroTitle = new QLabel( QStringLiteral( "Synapse Studio — Theme, Toolbar & Client UI" ), heroBox );
	heroTitle->setStyleSheet( QStringLiteral( "font-size: 14px; font-weight: 700; color: #FAFAFA;" ) );
	auto* heroSub = new QLabel(
		QStringLiteral( "Edit toolbar button sizing, visible commands, and student Lock/Timer text right inside Synapse Agent, "
						"or launch the 22-tool Photoshop Canvas for full visual design." ),
		heroBox );
	heroSub->setWordWrap( true );
	heroSub->setStyleSheet( QStringLiteral( "font-size: 11px; color: #A1A1AA;" ) );
	heroTextLayout->addWidget( heroTitle );
	heroTextLayout->addWidget( heroSub );
	heroLayout->addLayout( heroTextLayout, 1 );

	auto* launchStudioBtn = new QPushButton( QStringLiteral( "Open Photoshop Studio" ), heroBox );
	launchStudioBtn->setMinimumHeight( 34 );
	launchStudioBtn->setStyleSheet( QStringLiteral(
		"QPushButton { background-color: #7CE01A; color: #090D07; font-weight: 700; border-radius: 6px; padding: 6px 14px; border: none; }"
		"QPushButton:hover { background-color: #8DF028; }" ) );
	connect( launchStudioBtn, &QPushButton::clicked, this, &SynapseStudioPage::onOpenVisualStudio );
	heroLayout->addWidget( launchStudioBtn );

	mainLayout->addWidget( heroBox );

	// Section 1: Toolbar Style & Geometry
	auto* styleGroup = new QGroupBox( QStringLiteral( "Synapse Command Toolbar Style & Geometry (custom_theme.qss)" ), container );
	auto* styleGrid = new QGridLayout( styleGroup );
	styleGrid->setHorizontalSpacing( 14 );
	styleGrid->setVerticalSpacing( 8 );

	m_presetCombo = new QComboBox( styleGroup );
	m_presetCombo->addItems( {
		QStringLiteral( "Custom / Current QSS" ),
		QStringLiteral( "Uniform Dock (75 x 33 px)" ),
		QStringLiteral( "Synapse Slim Glass (Fit x 28 px)" ),
		QStringLiteral( "Ultra-Compact Micro (Fit x 25 px)" ),
		QStringLiteral( "Balanced Capsules (Fit x 32 px)" ),
	} );

	m_widthModeCombo = new QComboBox( styleGroup );
	m_widthModeCombo->addItems( {
		QStringLiteral( "Fit to label (Compact)" ),
		QStringLiteral( "Uniform fixed width (px)" ),
	} );

	m_uniformWidthSpin = new QSpinBox( styleGroup );
	m_uniformWidthSpin->setRange( 56, 160 );
	m_uniformWidthSpin->setSuffix( QStringLiteral( " px" ) );

	m_btnHeightSpin = new QSpinBox( styleGroup );
	m_btnHeightSpin->setRange( 22, 46 );
	m_btnHeightSpin->setSuffix( QStringLiteral( " px" ) );

	m_btnRadiusSpin = new QSpinBox( styleGroup );
	m_btnRadiusSpin->setRange( 2, 22 );
	m_btnRadiusSpin->setSuffix( QStringLiteral( " px" ) );

	m_fontSizeSpin = new QSpinBox( styleGroup );
	m_fontSizeSpin->setRange( 9, 16 );
	m_fontSizeSpin->setSuffix( QStringLiteral( " px" ) );

	m_padXSpin = new QSpinBox( styleGroup );
	m_padXSpin->setRange( 2, 20 );
	m_padXSpin->setSuffix( QStringLiteral( " px" ) );

	m_spacingSpin = new QSpinBox( styleGroup );
	m_spacingSpin->setRange( 1, 16 );
	m_spacingSpin->setSuffix( QStringLiteral( " px" ) );

	m_glassAlphaSpin = new QSpinBox( styleGroup );
	m_glassAlphaSpin->setRange( 15, 100 );
	m_glassAlphaSpin->setSuffix( QStringLiteral( " %" ) );

	styleGrid->addWidget( new QLabel( QStringLiteral( "Quick Preset:" ), styleGroup ), 0, 0 );
	styleGrid->addWidget( m_presetCombo, 0, 1 );
	styleGrid->addWidget( new QLabel( QStringLiteral( "Width Mode:" ), styleGroup ), 0, 2 );
	styleGrid->addWidget( m_widthModeCombo, 0, 3 );

	styleGrid->addWidget( new QLabel( QStringLiteral( "Button Length (Uniform):" ), styleGroup ), 1, 0 );
	styleGrid->addWidget( m_uniformWidthSpin, 1, 1 );
	styleGrid->addWidget( new QLabel( QStringLiteral( "Button Height:" ), styleGroup ), 1, 2 );
	styleGrid->addWidget( m_btnHeightSpin, 1, 3 );

	styleGrid->addWidget( new QLabel( QStringLiteral( "Corner Radius:" ), styleGroup ), 2, 0 );
	styleGrid->addWidget( m_btnRadiusSpin, 2, 1 );
	styleGrid->addWidget( new QLabel( QStringLiteral( "Font Size:" ), styleGroup ), 2, 2 );
	styleGrid->addWidget( m_fontSizeSpin, 2, 3 );

	styleGrid->addWidget( new QLabel( QStringLiteral( "Side Padding:" ), styleGroup ), 3, 0 );
	styleGrid->addWidget( m_padXSpin, 3, 1 );
	styleGrid->addWidget( new QLabel( QStringLiteral( "Button Spacing:" ), styleGroup ), 3, 2 );
	styleGrid->addWidget( m_spacingSpin, 3, 3 );

	styleGrid->addWidget( new QLabel( QStringLiteral( "Glass Opacity:" ), styleGroup ), 4, 0 );
	styleGrid->addWidget( m_glassAlphaSpin, 4, 1 );

	mainLayout->addWidget( styleGroup );

	// Section 2: Visible Toolbar Commands
	auto* cmdGroup = new QGroupBox( QStringLiteral( "Visible Toolbar Commands (toolbar_layout.json)" ), container );
	auto* cmdGrid = new QGridLayout( cmdGroup );
	cmdGrid->setHorizontalSpacing( 16 );
	cmdGrid->setVerticalSpacing( 6 );

	int idx = 0;
	for( const auto& feat : kFeatures )
	{
		const QString key = QString::fromLatin1( feat.key );
		auto* cb = new QCheckBox( QString::fromLatin1( feat.label ), cmdGroup );
		m_featureChecks.insert( key, cb );
		cmdGrid->addWidget( cb, idx / 4, idx % 4 );
		++idx;
	}
	mainLayout->addWidget( cmdGroup );

	// Section 3: Student Lock Screen & Focus Timer
	auto* clientGroup = new QGroupBox( QStringLiteral( "Student Lock Screen & Focus Timer (client_config.json)" ), container );
	auto* clientForm = new QFormLayout( clientGroup );
	clientForm->setVerticalSpacing( 8 );

	m_lockTitleEdit = new QLineEdit( clientGroup );
	m_lockTitleEdit->setPlaceholderText( QStringLiteral( "DIGIHUB LAB" ) );
	m_lockMessageEdit = new QLineEdit( clientGroup );
	m_lockMessageEdit->setPlaceholderText( QStringLiteral( "Screen locked by instructor. Please pay attention to the front." ) );

	auto* timerRow = new QHBoxLayout();
	m_timerEnabledCheck = new QCheckBox( QStringLiteral( "Show Focus Timer countdown by default" ), clientGroup );
	m_timerDurationSpin = new QSpinBox( clientGroup );
	m_timerDurationSpin->setRange( 1, 180 );
	m_timerDurationSpin->setSuffix( QStringLiteral( " min" ) );
	timerRow->addWidget( m_timerEnabledCheck );
	timerRow->addStretch( 1 );
	timerRow->addWidget( new QLabel( QStringLiteral( "Default Duration:" ), clientGroup ) );
	timerRow->addWidget( m_timerDurationSpin );

	m_syncPayloadCheck = new QCheckBox(
		QStringLiteral( "Sync theme & client_config.json to Auto-Updater Payload (\\\\192.168.1.50\\public\\Synapse\\4-Auto-Updater\\Payload)" ),
		clientGroup );
	m_syncPayloadCheck->setChecked( true );

	clientForm->addRow( QStringLiteral( "Lab Badge Title:" ), m_lockTitleEdit );
	clientForm->addRow( QStringLiteral( "Lock Message:" ), m_lockMessageEdit );
	clientForm->addRow( QStringLiteral( "Timer Defaults:" ), timerRow );
	clientForm->addRow( m_syncPayloadCheck );

	mainLayout->addWidget( clientGroup );

	// Live Actions Bar
	auto* actionRow = new QHBoxLayout();
	auto* applyNowBtn = new QPushButton( QStringLiteral( "Save Live Now" ), container );
	auto* restartMasterBtn = new QPushButton( QStringLiteral( "Save & Restart Synapse Command" ), container );
	restartMasterBtn->setStyleSheet( QStringLiteral(
		"QPushButton { background-color: #1F3214; color: #B7E34B; border: 1px solid #7CE01A; border-radius: 5px; padding: 5px 12px; font-weight: 600; }"
		"QPushButton:hover { background-color: #29441A; }" ) );

	m_statusLabel = new QLabel( QStringLiteral( "Ready" ), container );
	m_statusLabel->setStyleSheet( QStringLiteral( "color: #A1A1AA; font-size: 11px;" ) );

	actionRow->addWidget( applyNowBtn );
	actionRow->addWidget( restartMasterBtn );
	actionRow->addSpacing( 10 );
	actionRow->addWidget( m_statusLabel, 1 );
	mainLayout->addLayout( actionRow );
	mainLayout->addStretch( 1 );

	connect( applyNowBtn, &QPushButton::clicked, this, &SynapseStudioPage::onApplyNow );
	connect( restartMasterBtn, &QPushButton::clicked, this, &SynapseStudioPage::onRestartMaster );
	connect( m_presetCombo, QOverload<int>::of( &QComboBox::currentIndexChanged ), this, &SynapseStudioPage::onPresetChanged );
	connect( m_widthModeCombo, QOverload<int>::of( &QComboBox::currentIndexChanged ), this, &SynapseStudioPage::onWidthModeChanged );

	resetWidgets();
}

void SynapseStudioPage::resetWidgets()
{
	m_loading = true;
	loadToolbarThemeFromQss();
	loadToolbarLayout();
	loadClientConfig();
	m_presetCombo->setCurrentIndex( 0 );
	onWidthModeChanged( m_widthModeCombo->currentIndex() );
	m_loading = false;
}

void SynapseStudioPage::connectWidgetsToProperties()
{
	connect( m_presetCombo, QOverload<int>::of( &QComboBox::currentIndexChanged ), this, [this]( int ) {
		if( !m_loading ) Q_EMIT widgetsChanged();
	} );
	connect( m_widthModeCombo, QOverload<int>::of( &QComboBox::currentIndexChanged ), this, [this]( int ) {
		if( !m_loading ) Q_EMIT widgetsChanged();
	} );

	const auto spinList = {
		m_uniformWidthSpin, m_btnHeightSpin, m_btnRadiusSpin,
		m_fontSizeSpin, m_padXSpin, m_spacingSpin, m_glassAlphaSpin, m_timerDurationSpin
	};
	for( auto* spin : spinList )
	{
		connect( spin, QOverload<int>::of( &QSpinBox::valueChanged ), this, [this]( int ) {
			if( !m_loading ) Q_EMIT widgetsChanged();
		} );
	}

	for( auto* cb : m_featureChecks )
	{
		connect( cb, &QCheckBox::toggled, this, [this]( bool ) {
			if( !m_loading ) Q_EMIT widgetsChanged();
		} );
	}
	connect( m_timerEnabledCheck, &QCheckBox::toggled, this, [this]( bool ) {
		if( !m_loading ) Q_EMIT widgetsChanged();
	} );
	connect( m_syncPayloadCheck, &QCheckBox::toggled, this, [this]( bool ) {
		if( !m_loading ) Q_EMIT widgetsChanged();
	} );
	connect( m_lockTitleEdit, &QLineEdit::textChanged, this, [this]( const QString& ) {
		if( !m_loading ) Q_EMIT widgetsChanged();
	} );
	connect( m_lockMessageEdit, &QLineEdit::textChanged, this, [this]( const QString& ) {
		if( !m_loading ) Q_EMIT widgetsChanged();
	} );
}

void SynapseStudioPage::applyConfiguration()
{
	saveAll( false );
}

void SynapseStudioPage::onWidthModeChanged( int index )
{
	m_uniformWidthSpin->setEnabled( index == 1 );
}

void SynapseStudioPage::onPresetChanged( int index )
{
	if( m_loading || index <= 0 )
	{
		return;
	}
	m_loading = true;
	switch( index )
	{
	case 1: // Uniform Dock 75x33
		m_widthModeCombo->setCurrentIndex( 1 );
		m_uniformWidthSpin->setValue( 75 );
		m_btnHeightSpin->setValue( 33 );
		m_btnRadiusSpin->setValue( 13 );
		m_fontSizeSpin->setValue( 10 );
		m_padXSpin->setValue( 8 );
		m_spacingSpin->setValue( 8 );
		m_glassAlphaSpin->setValue( 35 );
		break;
	case 2: // Synapse Slim Glass
		m_widthModeCombo->setCurrentIndex( 0 );
		m_uniformWidthSpin->setValue( 86 );
		m_btnHeightSpin->setValue( 28 );
		m_btnRadiusSpin->setValue( 7 );
		m_fontSizeSpin->setValue( 11 );
		m_padXSpin->setValue( 8 );
		m_spacingSpin->setValue( 4 );
		m_glassAlphaSpin->setValue( 72 );
		break;
	case 3: // Ultra-Compact Micro
		m_widthModeCombo->setCurrentIndex( 0 );
		m_uniformWidthSpin->setValue( 76 );
		m_btnHeightSpin->setValue( 25 );
		m_btnRadiusSpin->setValue( 6 );
		m_fontSizeSpin->setValue( 10 );
		m_padXSpin->setValue( 6 );
		m_spacingSpin->setValue( 3 );
		m_glassAlphaSpin->setValue( 78 );
		break;
	case 4: // Balanced Capsules
		m_widthModeCombo->setCurrentIndex( 0 );
		m_uniformWidthSpin->setValue( 92 );
		m_btnHeightSpin->setValue( 32 );
		m_btnRadiusSpin->setValue( 10 );
		m_fontSizeSpin->setValue( 11 );
		m_padXSpin->setValue( 10 );
		m_spacingSpin->setValue( 5 );
		m_glassAlphaSpin->setValue( 72 );
		break;
	default:
		break;
	}
	onWidthModeChanged( m_widthModeCombo->currentIndex() );
	m_loading = false;
	Q_EMIT widgetsChanged();
}

void SynapseStudioPage::onOpenVisualStudio()
{
	QTcpSocket probe;
	probe.connectToHost( QStringLiteral( "127.0.0.1" ), 11420 );
	if( probe.waitForConnected( 250 ) )
	{
		probe.disconnectFromHost();
		QDesktopServices::openUrl( QUrl( QStringLiteral( "http://127.0.0.1:11420" ) ) );
		m_statusLabel->setText( QStringLiteral( "Opened running Synapse Studio (127.0.0.1:11420)." ) );
		return;
	}

	if( QFile::exists( kStudioExe ) && QProcess::startDetached( kStudioExe, {}, kProgDir ) )
	{
		m_statusLabel->setText( QStringLiteral( "Launched Photoshop Studio window." ) );
	}
	else
	{
		m_statusLabel->setText( QStringLiteral( "SynapseAgent.exe not found in C:/Program Files/DigiAgent." ) );
	}
}

void SynapseStudioPage::onApplyNow()
{
	saveAll( false );
}

void SynapseStudioPage::onRestartMaster()
{
	saveAll( true );
}

void SynapseStudioPage::loadToolbarThemeFromQss()
{
	QString qss = readTextFile( kLiveQss );
	if( qss.isEmpty() )
	{
		qss = readTextFile( kProgDir + QStringLiteral( "/custom_theme.qss" ) );
	}

	int spacing = 4;
	int btnH = 28;
	int btnRadius = 7;
	int fontSize = 11;
	int padX = 8;
	int minW = 72;
	int maxW = 140;
	int glassPct = 72;

	const QRegularExpression tbRe( QStringLiteral( "QToolBar\\s*\\{([^}]*)\\}" ) );
	if( const auto m = tbRe.match( qss ); m.hasMatch() )
	{
		const QString block = m.captured( 1 );
		const QRegularExpression spRe( QStringLiteral( "spacing\\s*:\\s*(\\d+)px" ) );
		if( const auto sm = spRe.match( block ); sm.hasMatch() )
		{
			spacing = sm.captured( 1 ).toInt();
		}
	}

	const QRegularExpression btnRe( QStringLiteral( "QToolBar#mainToolBar QToolButton,\\s*QToolBar#toolBar QToolButton\\s*\\{([^}]*)\\}" ) );
	if( const auto m = btnRe.match( qss ); m.hasMatch() )
	{
		const QString block = m.captured( 1 );
		btnH = extractPx( block, QStringLiteral( "min-height" ), btnH );
		btnRadius = extractPx( block, QStringLiteral( "border-radius" ), btnRadius );
		fontSize = extractPx( block, QStringLiteral( "font-size" ), fontSize );
		minW = extractPx( block, QStringLiteral( "min-width" ), minW );
		maxW = extractPx( block, QStringLiteral( "max-width" ), maxW );

		const QRegularExpression padRe( QStringLiteral( "padding\\s*:\\s*\\d+px\\s+(\\d+)px" ) );
		if( const auto pm = padRe.match( block ); pm.hasMatch() )
		{
			padX = pm.captured( 1 ).toInt();
		}

		const QRegularExpression alphaRe( QStringLiteral( "rgba\\(\\s*16\\s*,\\s*20\\s*,\\s*24\\s*,\\s*([0-9.]+)\\)" ) );
		if( const auto am = alphaRe.match( block ); am.hasMatch() )
		{
			glassPct = qBound( 15, qRound( am.captured( 1 ).toDouble() * 100.0 ), 100 );
		}
	}

	const bool isUniform = ( minW > 0 && minW == maxW && !qss.contains( QStringLiteral( "QToolButton[text=\"Distribute\"]" ) ) );
	m_widthModeCombo->setCurrentIndex( isUniform ? 1 : 0 );
	m_uniformWidthSpin->setValue( qBound( 56, isUniform ? minW : 86, 160 ) );
	m_btnHeightSpin->setValue( qBound( 22, btnH, 46 ) );
	m_btnRadiusSpin->setValue( qBound( 2, btnRadius, 22 ) );
	m_fontSizeSpin->setValue( qBound( 9, fontSize, 16 ) );
	m_padXSpin->setValue( qBound( 2, padX, 20 ) );
	m_spacingSpin->setValue( qBound( 1, spacing, 16 ) );
	m_glassAlphaSpin->setValue( glassPct );
}

void SynapseStudioPage::loadToolbarLayout()
{
	QStringList order = defaultOrder();
	QSet<QString> hiddenSet = {
		QStringLiteral( "Demo" ),
		QStringLiteral( "Collect" ),
		QStringLiteral( "Screenshot" ),
		QStringLiteral( "OpenWebsite" ),
	};

	const QString raw = readTextFile( kLiveLayout );
	if( !raw.isEmpty() )
	{
		const QJsonDocument doc = QJsonDocument::fromJson( raw.toUtf8() );
		if( doc.isObject() )
		{
			const QJsonObject obj = doc.object();
			QStringList parsedOrder;
			for( const auto& v : obj.value( QStringLiteral( "order" ) ).toArray() )
			{
				parsedOrder.append( v.toString() );
			}
			if( !parsedOrder.isEmpty() )
			{
				order = parsedOrder;
			}
			hiddenSet.clear();
			for( const auto& v : obj.value( QStringLiteral( "hidden" ) ).toArray() )
			{
				hiddenSet.insert( v.toString() );
			}
		}
	}

	m_layoutOrder = order;
	QSet<QString> visibleSet;
	for( const QString& item : order )
	{
		if( item != QStringLiteral( "separator" ) )
		{
			visibleSet.insert( item );
		}
	}

	for( auto it = m_featureChecks.begin(); it != m_featureChecks.end(); ++it )
	{
		const bool visible = visibleSet.contains( it.key() ) && !hiddenSet.contains( it.key() );
		it.value()->setChecked( visible );
	}
}

void SynapseStudioPage::loadClientConfig()
{
	QString title = QStringLiteral( "DIGIHUB LAB" );
	QString msg = QStringLiteral( "Screen locked by instructor. Please pay attention to the front." );
	int duration = 15;
	bool enabled = false;

	const QString raw = readTextFile( kLiveClientCfg );
	if( !raw.isEmpty() )
	{
		const QJsonDocument doc = QJsonDocument::fromJson( raw.toUtf8() );
		if( doc.isObject() )
		{
			const QJsonObject obj = doc.object();
			if( obj.contains( QStringLiteral( "title" ) ) )
			{
				title = obj.value( QStringLiteral( "title" ) ).toString( title );
			}
			if( obj.contains( QStringLiteral( "message" ) ) )
			{
				msg = obj.value( QStringLiteral( "message" ) ).toString( msg );
			}
			if( obj.contains( QStringLiteral( "timerDuration" ) ) )
			{
				duration = obj.value( QStringLiteral( "timerDuration" ) ).toInt( duration );
			}
			if( obj.contains( QStringLiteral( "timerEnabled" ) ) )
			{
				enabled = obj.value( QStringLiteral( "timerEnabled" ) ).toBool( enabled );
			}
		}
	}

	m_lockTitleEdit->setText( title );
	m_lockMessageEdit->setText( msg );
	m_timerDurationSpin->setValue( qBound( 1, duration, 180 ) );
	m_timerEnabledCheck->setChecked( enabled );
}

QString SynapseStudioPage::buildToolbarBlock() const
{
	const int h = m_btnHeightSpin->value();
	const int rad = m_btnRadiusSpin->value();
	const int fs = m_fontSizeSpin->value();
	const int px = m_padXSpin->value();
	const int sp = m_spacingSpin->value();
	const double alpha = m_glassAlphaSpin->value() / 100.0;
	const int barH = h + 12;
	const bool uniform = ( m_widthModeCombo->currentIndex() == 1 );
	const int minW = uniform ? m_uniformWidthSpin->value() : 58;
	const int maxW = uniform ? m_uniformWidthSpin->value() : 140;

	QString out = QStringLiteral(
		"QToolBar {\n"
		"    background-color: rgba(10, 14, 12, 0.22);\n"
		"    border-bottom: 1px solid rgba(255, 255, 255, 0.06);\n"
		"    padding: 4px 14px;\n"
		"    spacing: %1px;\n"
		"}\n"
		"QToolBar#toolBar {\n"
		"    background-color: rgba(10, 14, 12, 0.22);\n"
		"    border-bottom: 1px solid rgba(255, 255, 255, 0.06);\n"
		"    min-height: %2px;\n"
		"    max-height: %2px;\n"
		"}\n"
		"QToolBar QToolButton#qt_toolbar_ext_button {\n"
		"    qproperty-visible: false;\n"
		"    width: 0px;\n"
		"    max-width: 0px;\n"
		"    min-width: 0px;\n"
		"    height: 0px;\n"
		"    max-height: 0px;\n"
		"    min-height: 0px;\n"
		"    border: none;\n"
		"    background: transparent;\n"
		"    padding: 0px;\n"
		"    margin: 0px;\n"
		"}\n\n"
		"QToolBar#mainToolBar QToolButton, QToolBar#toolBar QToolButton {\n"
		"    background-color: rgba(16, 20, 24, %3);\n"
		"    border: 1px solid rgba(255, 255, 255, 0.09);\n"
		"    border-radius: %4px;\n"
		"    color: #E4E8EE;\n"
		"    font-weight: 600;\n"
		"    font-size: %5px;\n"
		"    padding: 0px %6px;\n"
		"    min-width: %7px;\n"
		"    max-width: %8px;\n"
		"    min-height: %9px;\n"
		"    max-height: %9px;\n"
		"}\n" )
		.arg( sp )
		.arg( barH )
		.arg( alpha, 0, 'f', 2 )
		.arg( rad )
		.arg( fs )
		.arg( px )
		.arg( minW )
		.arg( maxW )
		.arg( h );

	if( !uniform )
	{
		const int w68 = 64 + ( px - 8 );
		const int w74 = 70 + ( px - 8 );
		const int w78 = 76 + ( px - 8 );
		const int w84 = 82 + ( px - 8 );
		const int w90 = 88 + ( px - 8 );
		out += QStringLiteral(
			"QToolBar#mainToolBar QToolButton[text=\"Timer\"], QToolBar#toolBar QToolButton[text=\"Timer\"],\n"
			"QToolBar#mainToolBar QToolButton[text=\"Log in\"], QToolBar#toolBar QToolButton[text=\"Log in\"] {\n"
			"    min-width: %1px; max-width: %1px;\n"
			"}\n"
			"QToolBar#mainToolBar QToolButton[text=\"Log off\"], QToolBar#toolBar QToolButton[text=\"Log off\"],\n"
			"QToolBar#mainToolBar QToolButton[text=\"Launch\"], QToolBar#toolBar QToolButton[text=\"Launch\"],\n"
			"QToolBar#mainToolBar QToolButton[text=\"Freeze\"], QToolBar#toolBar QToolButton[text=\"Freeze\"] {\n"
			"    min-width: %2px; max-width: %2px;\n"
			"}\n"
			"QToolBar#mainToolBar QToolButton[text=\"Reboot\"], QToolBar#toolBar QToolButton[text=\"Reboot\"],\n"
			"QToolBar#mainToolBar QToolButton[text=\"Remote\"], QToolBar#toolBar QToolButton[text=\"Remote\"],\n"
			"QToolBar#mainToolBar QToolButton[text=\"Monitor\"], QToolBar#toolBar QToolButton[text=\"Monitor\"] {\n"
			"    min-width: %3px; max-width: %3px;\n"
			"}\n"
			"QToolBar#mainToolBar QToolButton[text=\"Power on\"], QToolBar#toolBar QToolButton[text=\"Power on\"],\n"
			"QToolBar#mainToolBar QToolButton[text=\"Message\"], QToolBar#toolBar QToolButton[text=\"Message\"],\n"
			"QToolBar#mainToolBar QToolButton[text=\"Power off\"], QToolBar#toolBar QToolButton[text=\"Power off\"] {\n"
			"    min-width: %4px; max-width: %4px;\n"
			"}\n"
			"QToolBar#mainToolBar QToolButton[text=\"Distribute\"], QToolBar#toolBar QToolButton[text=\"Distribute\"] {\n"
			"    min-width: %5px; max-width: %5px;\n"
			"}\n" )
			.arg( w68 )
			.arg( w74 )
			.arg( w78 )
			.arg( w84 )
			.arg( w90 );
	}

	return out;
}

bool SynapseStudioPage::saveAll( bool restartMaster )
{
	// 1. Update custom_theme.qss
	QString qss = readTextFile( kLiveQss );
	if( qss.isEmpty() )
	{
		qss = readTextFile( kProgDir + QStringLiteral( "/custom_theme.qss" ) );
	}
	bool qssOk = false;
	if( !qss.isEmpty() )
	{
		const int startIdx = qss.indexOf( QStringLiteral( "QToolBar {" ) );
		const int endIdx = qss.indexOf( QStringLiteral( "QToolBar#mainToolBar QToolButton:hover" ) );
		if( startIdx >= 0 && endIdx > startIdx )
		{
			qss = qss.left( startIdx ) + buildToolbarBlock() + qss.mid( endIdx );
			qssOk = writeTextFile( kLiveQss, qss );
			writeTextFile( kProgDir + QStringLiteral( "/custom_theme.qss" ), qss );
			if( QDir( kRepoPatchDir ).exists() )
			{
				writeTextFile( kRepoPatchDir + QStringLiteral( "/custom_theme.qss" ), qss );
			}
			if( m_syncPayloadCheck->isChecked() && QDir( kPayloadDir ).exists() )
			{
				writeTextFile( kPayloadDir + QStringLiteral( "/custom_theme.qss" ), qss );
			}
		}
	}

	// 2. Update toolbar_layout.json preserving relative positions and separators
	QStringList newOrder;
	QSet<QString> placed;
	for( const QString& item : m_layoutOrder )
	{
		if( item == QStringLiteral( "separator" ) )
		{
			newOrder.append( item );
			continue;
		}
		auto* cb = m_featureChecks.value( item, nullptr );
		if( cb && cb->isChecked() )
		{
			newOrder.append( item );
			placed.insert( item );
		}
	}

	QStringList newHidden;
	for( const auto& feat : kFeatures )
	{
		const QString key = QString::fromLatin1( feat.key );
		auto* cb = m_featureChecks.value( key, nullptr );
		if( cb && cb->isChecked() )
		{
			if( !placed.contains( key ) )
			{
				newOrder.append( key );
				placed.insert( key );
			}
		}
		else
		{
			newHidden.append( key );
		}
	}
	m_layoutOrder = newOrder;

	QJsonObject layoutObj;
	QJsonArray orderArr;
	for( const QString& s : newOrder ) orderArr.append( s );
	QJsonArray hiddenArr;
	for( const QString& s : newHidden ) hiddenArr.append( s );
	layoutObj.insert( QStringLiteral( "order" ), orderArr );
	layoutObj.insert( QStringLiteral( "hidden" ), hiddenArr );
	const QString layoutJson = QString::fromUtf8( QJsonDocument( layoutObj ).toJson( QJsonDocument::Indented ) );
	const bool layoutOk = writeTextFile( kLiveLayout, layoutJson );

	// 3. Update client_config.json (preserving any extra keys if present)
	QJsonObject clientObj;
	const QString prevClient = readTextFile( kLiveClientCfg );
	if( !prevClient.isEmpty() )
	{
		const QJsonDocument prevDoc = QJsonDocument::fromJson( prevClient.toUtf8() );
		if( prevDoc.isObject() )
		{
			clientObj = prevDoc.object();
		}
	}
	clientObj.insert( QStringLiteral( "title" ), m_lockTitleEdit->text().trimmed().isEmpty() ? QStringLiteral( "DIGIHUB LAB" ) : m_lockTitleEdit->text().trimmed() );
	clientObj.insert( QStringLiteral( "message" ), m_lockMessageEdit->text().trimmed() );
	clientObj.insert( QStringLiteral( "timerEnabled" ), m_timerEnabledCheck->isChecked() );
	clientObj.insert( QStringLiteral( "timerDuration" ), m_timerDurationSpin->value() );
	const QString clientJson = QString::fromUtf8( QJsonDocument( clientObj ).toJson( QJsonDocument::Indented ) );
	const bool clientOk = writeTextFile( kLiveClientCfg, clientJson );
	if( m_syncPayloadCheck->isChecked() && QDir( kPayloadDir ).exists() )
	{
		writeTextFile( kPayloadDir + QStringLiteral( "/client_config.json" ), clientJson );
	}

	if( restartMaster )
	{
		QProcess::execute( QStringLiteral( "taskkill.exe" ), { QStringLiteral( "/F" ), QStringLiteral( "/IM" ), QStringLiteral( "digiagent-master.exe" ) } );
		QProcess::startDetached( kMasterExe, {}, kProgDir );
		m_statusLabel->setText( QStringLiteral( "Saved theme/layout/client_config and restarted Synapse Command." ) );
	}
	else if( qssOk && layoutOk && clientOk )
	{
		m_statusLabel->setText( QStringLiteral( "Saved QSS, toolbar_layout.json, and client_config.json." ) );
	}
	else
	{
		m_statusLabel->setText( QStringLiteral( "Partially saved — check C:/ProgramData/DigiAgent permissions." ) );
	}
	return qssOk && layoutOk && clientOk;
}

SynapseStudioPlugin::SynapseStudioPlugin( QObject* parent )
	: QObject( parent )
{
}

ConfigurationPage* SynapseStudioPlugin::createConfigurationPage()
{
	return new SynapseStudioPage();
}
