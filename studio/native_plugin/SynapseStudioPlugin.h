#pragma once

#include "VeyonPluginAbi.h"

#include <QMap>
#include <QStringList>

class QCheckBox;
class QComboBox;
class QLabel;
class QLineEdit;
class QPushButton;
class QSpinBox;

class SynapseStudioPage : public ConfigurationPage
{
	Q_OBJECT
public:
	explicit SynapseStudioPage( QWidget* parent = nullptr );
	~SynapseStudioPage() override = default;

	void resetWidgets() override;
	void connectWidgetsToProperties() override;
	void applyConfiguration() override;

private Q_SLOTS:
	void onPresetChanged( int index );
	void onWidthModeChanged( int index );
	void onOpenVisualStudio();
	void onRestartMaster();
	void onApplyNow();

private:
	void loadToolbarThemeFromQss();
	void loadToolbarLayout();
	void loadClientConfig();
	bool saveAll( bool restartMaster );
	QString buildToolbarBlock() const;

	bool m_loading{ false };

	QComboBox* m_presetCombo{ nullptr };
	QComboBox* m_widthModeCombo{ nullptr };
	QSpinBox* m_uniformWidthSpin{ nullptr };
	QSpinBox* m_btnHeightSpin{ nullptr };
	QSpinBox* m_btnRadiusSpin{ nullptr };
	QSpinBox* m_fontSizeSpin{ nullptr };
	QSpinBox* m_padXSpin{ nullptr };
	QSpinBox* m_spacingSpin{ nullptr };
	QSpinBox* m_glassAlphaSpin{ nullptr };

	QMap<QString, QCheckBox*> m_featureChecks;
	QStringList m_layoutOrder;

	QLineEdit* m_lockTitleEdit{ nullptr };
	QLineEdit* m_lockMessageEdit{ nullptr };
	QCheckBox* m_timerEnabledCheck{ nullptr };
	QSpinBox* m_timerDurationSpin{ nullptr };
	QCheckBox* m_syncPayloadCheck{ nullptr };

	QLabel* m_statusLabel{ nullptr };
};

class SynapseStudioPlugin : public QObject,
							public PluginInterface,
							public ConfigurationPagePluginInterface
{
	Q_OBJECT
	Q_PLUGIN_METADATA( IID PluginInterface_iid )
	Q_INTERFACES( PluginInterface ConfigurationPagePluginInterface )
public:
	explicit SynapseStudioPlugin( QObject* parent = nullptr );
	~SynapseStudioPlugin() override = default;

	Plugin::Uid uid() const override
	{
		return Plugin::Uid( QStringLiteral( "{b7e34b11-7ce0-4a19-9a08-53794e617073}" ) );
	}

	QVersionNumber version() const override
	{
		return QVersionNumber( 1, 0, 0 );
	}

	QString name() const override
	{
		return QStringLiteral( "Synapse Studio" );
	}

	QString description() const override
	{
		return QStringLiteral( "Configure Synapse Command toolbar layout, button sizing, presets, and student Lock/Timer UI." );
	}

	QString vendor() const override
	{
		return QStringLiteral( "DHIC Synapse" );
	}

	QString copyright() const override
	{
		return QStringLiteral( "Copyright (c) 2026 DIGIHUB" );
	}

	Plugin::Flags flags() const override
	{
		return Plugin::Flag::NoFlags;
	}

	void upgrade( const QVersionNumber& oldVersion ) override
	{
		Q_UNUSED( oldVersion )
	}

	ConfigurationPage* createConfigurationPage() override;
};
