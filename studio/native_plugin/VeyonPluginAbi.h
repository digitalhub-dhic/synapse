#pragma once

#include <QFlags>
#include <QObject>
#include <QString>
#include <QUuid>
#include <QVersionNumber>
#include <QWidget>
#include <QtPlugin>

namespace Plugin {

using Uid = QUuid;

enum class Flag
{
	NoFlags = 0x00,
	ProvidesDefaultImplementation = 0x01,
};

Q_DECLARE_FLAGS( Flags, Flag )
Q_DECLARE_OPERATORS_FOR_FLAGS( Flags )

} // namespace Plugin

class PluginInterface
{
public:
	virtual Plugin::Uid uid() const = 0;
	virtual QVersionNumber version() const = 0;
	virtual QString name() const = 0;
	virtual QString description() const = 0;
	virtual QString vendor() const = 0;
	virtual QString copyright() const = 0;
	virtual Plugin::Flags flags() const
	{
		return {};
	}
	virtual void upgrade( const QVersionNumber& oldVersion )
	{
		Q_UNUSED( oldVersion )
	}
};

#define PluginInterface_iid "io.veyon.Veyon.Plugins.PluginInterface"
Q_DECLARE_INTERFACE( PluginInterface, PluginInterface_iid )

class Q_DECL_IMPORT ConfigurationPage : public QWidget
{
	Q_OBJECT
public:
	explicit ConfigurationPage( QWidget* parent = nullptr );
	~ConfigurationPage() override = default;

	virtual void resetWidgets() = 0;
	virtual void connectWidgetsToProperties() = 0;
	virtual void applyConfiguration() = 0;

Q_SIGNALS:
	void widgetsChanged();
};

class ConfigurationPagePluginInterface
{
public:
	virtual ConfigurationPage* createConfigurationPage() = 0;
};

#define ConfigurationPagePluginInterface_iid "io.veyon.Veyon.Plugins.ConfigurationPagePluginInterface"
Q_DECLARE_INTERFACE( ConfigurationPagePluginInterface, ConfigurationPagePluginInterface_iid )
